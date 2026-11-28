from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict
import threading
from urllib.parse import quote

from fastapi.testclient import TestClient
import pytest

from cachepol.db import Read, ReadFailure
from cachepol.payloads import payload_for_key
from cachepol.policies import create_policy
from cachepol.service import ServiceConfig, ServiceError, create_app


class StubDB:
    """Isolated unit double, never used by real integration or smoke."""
    def __init__(self):
        self.count = self.ok = 0
        self.closed = False
        self.failure = None
        self.missing = False
        self.corrupt = False
        self.entered = self.release = None
        self.barrier = None

    def open(self): pass
    def close(self): self.closed = True
    def health(self): return not self.closed
    def counters(self): return dict(db_select_attempts=self.count, db_select_ok=self.ok, db_errors=self.count-self.ok)
    def reset_counters(self): self.count = self.ok = 0
    def prewarm(self): return dict(rows=4, cache_state="unchanged")

    def read(self, key):
        if self.barrier is not None:
            self.barrier.wait(5)
        if self.entered is not None:
            self.entered.set()
            assert self.release.wait(5), "test release was not signaled"
        self.count += 1
        if self.failure:
            raise self.failure
        self.ok += 1
        return Read(None if self.missing else b"corrupt" if self.corrupt else payload_for_key(key), .01)


@contextmanager
def client_for(config=None, database=None, **kwargs):
    db = database or StubDB()
    app = create_app(config, database=db, **kwargs)
    with TestClient(app, client=("127.0.0.1", 51000)) as client:
        yield client, app.state.runtime, db


@pytest.mark.parametrize("name,sequence", [("lru_all", ["MISS", "HIT", "HIT"]),
                                           ("lru_twohit", ["MISS", "MISS", "HIT"]),
                                           ("lfu_all", ["MISS", "HIT", "HIT"])])
def test_cache_aside_headers_and_metrics(name, sequence):
    with client_for(ServiceConfig(policy_name=name)) as (client, rt, db):
        responses = [client.get("/items/a") for _ in range(3)]
        assert [r.headers["X-Cache"] for r in responses] == sequence
        assert all(r.content == payload_for_key("a") and r.status_code == 200 for r in responses)
        assert db.count == sequence.count("MISS")
        for r in responses:
            assert float(r.headers["X-Service-Ms"]) >= 0
            assert ("X-DB-Query-Ms" in r.headers) == (r.headers["X-Cache"] == "MISS")
        stats = client.get("/stats").json()
        assert stats["requests"] == stats["hits"]+stats["misses"] == 3
        assert stats["completed_misses"] == stats["db_select_ok"] == stats["misses"]
        assert stats["latency_p95_ms"] is None and stats["unavailable_reasons"]["latency_p95_ms"]
        assert client.get("/health").status_code == 200


@pytest.mark.parametrize("key", ["ế🙂", "a/b", "/leading/", "a?b#c", "%2F", "x% y", "' OR 1=1; --", "a..b"])
def test_url_encoded_identity(key):
    with client_for() as (client, rt, db):
        path = "/items/"+quote(key, safe="")
        a, b = client.get(path), client.get(path)
        assert a.status_code == b.status_code == 200
        assert a.content == b.content == payload_for_key(key)
        assert rt.stats()["resident_keys"] == [key]
        assert db.count == 1


@pytest.mark.parametrize("path", ["/items/", "/items/%00", "/items/%FF", "/items/"+"x"*1025])
def test_invalid_key_rejected_without_lookup(path):
    with client_for() as (client, rt, db):
        response = client.get(path)
        assert response.status_code == 422 and response.json()["error"]["code"] == "invalid_key"
        assert rt.stats()["requests"] == db.count == 0


@pytest.mark.parametrize("kind,status", [("missing", 404), ("query", 503), ("connection", 503), ("corrupt", 502)])
def test_failures_never_complete_or_admit(kind, status):
    db = StubDB()
    db.missing, db.corrupt = kind == "missing", kind == "corrupt"
    if kind in ("query", "connection"):
        db.failure = ReadFailure(kind, .01 if kind == "query" else None)
    with client_for(ServiceConfig(policy_name="lru_twohit"), db) as (client, rt, _):
        response = client.get("/items/a")
        assert response.status_code == status and response.headers["X-Cache"] == "MISS"
        stats = rt.stats()
        assert stats["requests"] == stats["misses"] == stats["failed_misses"] == stats["http_errors"] == 1
        assert stats["completed_misses"] == stats["admissions"] == stats["admission_rejects"] == 0
        assert stats["resident_keys"] == stats["ghost_keys"] == []
        assert stats["active_requests"] == 0


@pytest.mark.parametrize("body", [dict(policy_name="unknown", budget_bytes=1),
                                  dict(policy_name="lru_all", budget_bytes=True),
                                  dict(policy_name="lru_all", budget_bytes=0),
                                  dict(policy_name="lru_all", budget_bytes=2500, ghost_fraction=0),
                                  dict(policy_name="lru_all", budget_bytes=2500, ghost_fraction=.25),
                                  dict(policy_name="lru_all", budget_bytes=2500, extra=1)])
def test_invalid_reset_does_not_destroy_state(body):
    with client_for() as (client, rt, db):
        client.get("/items/a")
        before = rt.stats()
        assert client.post("/reset", json=body).status_code == 422
        assert rt.stats() == before


def test_reset_phase_order_and_prewarm_exclusion():
    with client_for() as (client, rt, db):
        assert client.post("/phase", json=dict(phase="scan")).status_code == 409
        for phase in ("warmup", "pre", "scan", "post"):
            assert client.post("/phase", json=dict(phase=phase)).status_code == 200
            client.get("/items/a")
        assert client.post("/phase", json=dict(phase="done")).status_code == 200
        stats = rt.stats()
        assert stats["requests"] == 4 and stats["misses"] == 1
        assert stats["phase_history"]["pre"]["policy_deltas"]["hits"] == 1
        assert stats["phase_history"]["pre"]["peak_logical_bytes"] == 1089
        assert client.get("/items/a").status_code == 409
        assert client.post("/prewarm").status_code == 200
        assert rt.stats() == stats
        old = rt.policy
        response = client.post("/reset", json=asdict(ServiceConfig(policy_name="lru_twohit", budget_bytes=2200)))
        assert response.status_code == 200
        assert rt.policy is not old and old._memory_observer is None
        assert rt.stats()["requests"] == db.count == 0 and rt.stats()["phase_history"] == {}


def test_independent_instances_and_injected_factory():
    calls = []

    def factory(*args):
        calls.append(args)
        return create_policy(*args)

    with client_for(policy_factory=factory) as (a, ar, _), client_for() as (b, br, _):
        a.get("/items/a")
        assert ar.stats()["requests"] == 1 and br.stats()["requests"] == 0
        assert calls == [("lru_all", 2500, .1)]


def test_controls_reject_external_and_forwarded_headers():
    app = create_app(database=StubDB())
    with TestClient(app, client=("203.0.113.2", 1)) as client:
        for path in ("/stats", "/reset", "/phase", "/prewarm"):
            response = client.get(path, headers={"X-Forwarded-For": "127.0.0.1"}) if path == "/stats" else client.post(path, json={})
            assert response.status_code == 403


@pytest.mark.parametrize("name", ["lru_all", "lru_twohit", "lfu_all"])
def test_concurrent_duplicate_completions_stats_reset_safety(name):
    db = StubDB()
    db.entered, db.release = threading.Event(), threading.Event()
    db.barrier = threading.Barrier(4)
    with client_for(ServiceConfig(policy_name=name), db) as (client, rt, _):
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(rt.get, "a") for _ in range(3)]
            db.barrier.wait(5)  # all three have reached origin I/O without the policy lock
            assert db.entered.wait(5)
            assert rt.stats()["active_requests"] == 3
            assert client.post("/reset", json=asdict(ServiceConfig())).status_code == 409
            assert client.post("/phase", json=dict(phase="warmup")).status_code == 409
            db.release.set()
            responses = [f.result(5) for f in futures]
        assert all(r.status_code == 200 and r.headers["X-Cache"] == "MISS" for r in responses)
        stats = rt.stats()
        assert stats["requests"] == stats["completed_misses"] == db.count == 3
        assert stats["admissions"] == 1
        assert stats["duplicate_completions"] == (1 if name == "lru_twohit" else 2)
        assert stats["admission_rejects"] == (1 if name == "lru_twohit" else 0)
        assert stats["resident_bytes"] == 1089 and stats["active_requests"] == 0


def test_shutdown_waits_for_inflight_request_and_rejects_new():
    db = StubDB()
    db.entered, db.release = threading.Event(), threading.Event()
    with client_for(database=db) as (client, rt, _):
        with ThreadPoolExecutor(max_workers=2) as executor:
            future = executor.submit(rt.get, "a")
            assert db.entered.wait(5)
            with pytest.raises(TimeoutError):
                rt.shutdown(timeout=.01)
            assert not db.closed
            assert client.get("/items/b").status_code == 503
            db.release.set()
            assert future.result(5).status_code == 200
        rt.shutdown()
        assert db.closed and rt.policy._memory_observer is None


def test_item_path_never_takes_full_key_snapshot():
    snapshots = []

    def factory(*args):
        policy = create_policy(*args)
        original = policy.snapshot

        def snapshot():
            snapshots.append(1)
            return original()

        policy.snapshot = snapshot
        return policy

    with client_for(policy_factory=factory) as (client, rt, db):
        for _ in range(10):
            assert client.get("/items/a").status_code == 200
        assert snapshots == []
        assert client.get("/stats").status_code == 200
        assert len(snapshots) == 1


def test_http_phase_peak_includes_opening_not_global_delta():
    large = "k"*911  # resident cost 1999 B versus a's 1089 B
    with client_for(ServiceConfig(budget_bytes=2000)) as (client, rt, db):
        for phase, key in zip(("warmup", "pre", "scan", "post"), (large, "a", "a", "a"), strict=True):
            assert client.post("/phase", json=dict(phase=phase)).status_code == 200
            assert client.get("/items/"+key).status_code == 200
        finished = client.post("/phase", json=dict(phase="done")).json()
        assert [finished["phase_history"][p]["peak_logical_bytes"] for p in ("warmup", "pre", "scan", "post")] == [1999, 1999, 1089, 1089]
