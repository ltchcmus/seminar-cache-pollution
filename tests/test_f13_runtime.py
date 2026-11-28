"""Owner QA: controlled failures against an isolated real PostgreSQL and loopback HTTP."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import psycopg
import psutil
import pytest

from cachepol.db import Database, DBConfig
from cachepol.payloads import payload_for_key
from cachepol.policies import create_policy
from cachepol.service import ServiceConfig
from measure import runner
from tests.service_support import running_http, sql_evidence
from tests.test_service_integration import postgres


def wait_for(probe):
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        if result := probe():
            return result
        time.sleep(.01)
    raise AssertionError("expected PostgreSQL or HTTP state was not reached")


@pytest.mark.parametrize("stage", [0, 1, 2])
def test_docker_setup_failure_reports_stage_without_leaking_diagnostics(monkeypatch, tmp_path, stage):
    calls = []
    def call(args, **kwargs):
        calls.append(args)
        if len(calls) == stage + 1:
            raise subprocess.CalledProcessError(1, args, stderr=b"test-private-env-value")
    monkeypatch.setattr(runner.subprocess, "run", call)
    (tmp_path / ".env").touch()
    monkeypatch.setattr(runner, "REPO", tmp_path)
    with pytest.raises(runner.DockerSetupError, match=("Engine unavailable", "configuration invalid", "startup failed")[stage]) as err:
        runner.postgres_up()
    assert "test-private" not in str(err.value)
    assert len(calls) == stage + 1


def test_copy_statement_timeout_rolls_back_all_rows_and_recovers(postgres, record_property):
    db = Database(replace(DBConfig.from_env(), pool_size=1))
    db.open()
    try:
        items = {key: payload_for_key(key) for key in (f"qa:f13-copy:{i}" for i in range(3000))}
        def inspect():
            with db.pool.connection() as conn:
                return dict(conn.execute("SELECT key, payload FROM items WHERE key LIKE 'qa:f13-copy:%'").fetchall())
        def timeout(value):
            with db.pool.connection() as conn:
                conn.execute("SELECT set_config('statement_timeout', %s, false)", (value,))
        assert inspect() == {}
        timeout("10ms")
        try:
            with pytest.raises(psycopg.errors.QueryCanceled) as failure:
                db.seed(items)
            assert "copy" in str(failure.value).lower() or "statement timeout" in str(failure.value).lower()
            assert failure.value.sqlstate == "57014"
        finally:
            timeout("3s")
        assert inspect() == {}
        first = db.seed(items)
        second = db.seed(items)
        actual = inspect()
        assert actual == items and first["inserted_rows"] == len(items) and second["inserted_rows"] == 0
        assert all(v == 0 for v in db.counters().values())
        record_property("copy_timeout_rollback", json.dumps(dict(sqlstate="57014", rolled_back_rows=0,
                        restored=len(actual), payload_hash=hashlib.sha256(b"".join(actual[k] for k in sorted(actual))).hexdigest())))
    finally:
        with db.pool.connection() as conn:
            conn.execute("DELETE FROM items WHERE key LIKE 'qa:f13-copy:%'")
        db.close()


@pytest.mark.parametrize("signal", ["cancel", "terminate"])
def test_inflight_sql_failure_never_admits_and_pool_recovers(postgres, signal, record_property):
    db = Database(replace(DBConfig.from_env(), pool_size=1))
    name = ServiceConfig(policy_name="lru_twohit")
    with running_http(name, db) as (client, runtime), ThreadPoolExecutor(max_workers=1) as worker:
        with db.pool.connection() as conn:
            pid = conn.info.backend_pid
        zero = sql_evidence(postgres)["calls"]
        with postgres.pool.connection() as admin:
            with admin.transaction():
                admin.execute("LOCK TABLE items IN ACCESS EXCLUSIVE MODE")
                job = worker.submit(client.get, "/items/qa:concurrent")
                wait_for(lambda: admin.execute("SELECT wait_event_type='Lock' FROM pg_stat_activity WHERE pid=%s", (pid,)).fetchone() == (True,))
                assert client.post("/reset", json=asdict(name)).status_code == 409
                statement = {"cancel": "SELECT pg_cancel_backend(%s)", "terminate": "SELECT pg_terminate_backend(%s)"}[signal]
                assert admin.execute(statement, (pid,)).fetchone() == (True,)
                failed = job.result(5)
        assert failed.status_code == 503 and failed.headers["X-DB-Select-Attempted"] == "1"
        stats = runtime.stats()
        assert stats["db_select_attempts"] == stats["query_errors"] == 1
        assert stats["db_select_ok"] == stats["completed_misses"] == 0
        assert stats["resident_keys"] == stats["ghost_keys"] == []
        assert sql_evidence(postgres)["calls"] == zero  # pg_stat_statements counts completed invocations
        reset = client.post("/reset", json=asdict(name))
        assert reset.status_code == 200 and reset.json()["generation"] == 2
        responses = [client.get("/items/qa:concurrent") for _ in range(3)]
        assert [r.status_code for r in responses] == [200, 200, 200]
        assert [r.headers["X-Cache"] for r in responses] == ["MISS", "MISS", "HIT"]
        assert sql_evidence(postgres)["calls"] - zero == 2
        record_property("sql_inflight_probe", json.dumps(dict(signal=signal, status=503, recovery=["MISS","MISS","HIT"],
                                                              independent_successful_selects=2)))


def test_pool_exhaustion_fails_before_select_then_reuses_connection(postgres):
    db = Database(replace(DBConfig.from_env(), pool_size=1, timeout_s=.3))
    with running_http(ServiceConfig(), db) as (client, runtime):
        before = sql_evidence(postgres)["calls"]
        with db.pool.connection() as held:
            pid = held.info.backend_pid
            failed = client.get("/items/a")
            assert failed.status_code == 503 and failed.headers["X-DB-Select-Attempted"] == "0"
            assert runtime.stats()["db_errors"] == runtime.stats()["connection_errors"] == 1
        assert client.get("/items/a").headers["X-Cache"] == "MISS"
        assert client.get("/items/a").headers["X-Cache"] == "HIT"
        with db.pool.connection() as reused:
            assert reused.info.backend_pid == pid
        assert sql_evidence(postgres)["calls"] - before == 1
    assert db.pool.closed


def test_mixed_concurrent_hits_misses_resets_and_clean_same_service_restart(postgres):
    for iteration in range(2):
        service = ServiceConfig(policy_name="lru_all")
        observed = Database(DBConfig.from_env())
        with running_http(service, observed) as (client, _), ThreadPoolExecutor(max_workers=4) as pool:
            before = sql_evidence(postgres)["calls"]
            assert client.get("/items/a").headers["X-Cache"] == "MISS"
            with postgres.pool.connection() as admin, admin.transaction():
                admin.execute("LOCK TABLE items IN ACCESS EXCLUSIVE MODE")
                jobs = [pool.submit(client.get, f"/items/{key}") for key in ("b", "x")]
                wait_for(lambda: client.get("/stats").json()["active_requests"] == 2)
                assert client.get("/items/a").headers["X-Cache"] == "HIT"
                assert [r.status_code for r in pool.map(lambda _: client.post("/reset", json=asdict(service)), range(2))] == [409, 409]
                assert client.get("/stats").json()["generation"] == 1
            assert [job.result(5).headers["X-Cache"] for job in jobs] == ["MISS", "MISS"]
            assert sql_evidence(postgres)["calls"] - before == 3
            for generation, policy in enumerate(("lru_twohit", "lfu_all", "lru_all"), 2):
                reset = client.post("/reset", json=asdict(replace(service, policy_name=policy))).json()
                assert reset["generation"] == generation
                assert reset["resident_keys"] == reset["ghost_keys"] == []
                assert reset["requests"] == reset["db_select_attempts"] == 0
        assert observed.pool.closed


def test_real_service_refuses_startup_when_postgres_unreachable(record_property):
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        env = dict(os.environ, CACHEPOL_DB_PORT=str(unused.getsockname()[1]))
        command = [sys.executable, "scripts/serve.py", "--port", "0"]
        process = subprocess.run(command, env=env, capture_output=True, text=True, timeout=15)
        assert process.returncode == 3
        assert "Application startup failed" in process.stderr
        assert "Uvicorn running" not in process.stderr
        record_property("startup_failure", "production launcher exit 3; unusable DB on reserved loopback port")


@pytest.mark.parametrize("policy", ["lru_all", "lru_twohit", "lfu_all"])
def test_bounded_policy_long_state_observation(policy, record_property):
    proc = psutil.Process()
    start = time.perf_counter()
    cpu_before = sum(proc.cpu_times()[:2])
    cache = create_policy(policy, 2048)
    rss = []
    for block in range(3):
        for i in range(10000):
            k = f"ắ{block}:{i}" if i % 3 else "repeated"
            lookup = cache.lookup(k)
            if not lookup.hit:
                cache.complete_miss(k, bytes(32 if i % 13 else 4096))
            if i % 200 == 0:
                state = cache.snapshot()
                assert state["resident_bytes"] + state["ghost_bytes"] <= 2048
                assert not set(state["resident_keys"]) & set(state["ghost_keys"])
                state["resident_keys"].append("mutable returned copy")
                assert "mutable returned copy" not in cache.snapshot()["resident_keys"]
        rss.append(proc.memory_info().rss)
    record_property("bounded_stability",json.dumps(dict(policy=policy,requests=30000,
                    elapsed_s=time.perf_counter()-start,rss_bytes=rss,cpu_s=sum(proc.cpu_times()[:2])-cpu_before)))

@pytest.mark.parametrize("point", ["sim_replay", "http_replay", "compression"])
def test_interrupted_runner_retains_failure_and_rejects_resume(postgres, tmp_path, monkeypatch, point):
    from cachepol import driver, simulator
    from measure.verify import run as verify

    output = tmp_path / "interrupted attempt"
    if point == "http_replay":
        dispatch = driver._dispatch
        sent = []
        async def interrupted(client, row):
            if len(sent) == 3:
                raise KeyboardInterrupt(point)
            outcome = await dispatch(client, row)
            sent.append(row)
            return outcome
        monkeypatch.setattr(driver, "_dispatch", interrupted)
    elif point == "sim_replay":
        policy = simulator.create_policy
        def interrupted(*args, **kwargs):
            result = policy(*args, **kwargs)
            lookup = type(result).lookup
            calls = []
            def interrupted_lookup(self, key):
                if len(calls) == 3:
                    raise KeyboardInterrupt(point)
                calls.append(key)
                return lookup(self, key)
            monkeypatch.setattr(type(result), "lookup", interrupted_lookup)
            return result
        monkeypatch.setattr(simulator, "create_policy", interrupted)
    else:
        import gzip
        write = gzip.GzipFile.write
        writes = 0
        def interrupted_write(self, data):
            nonlocal writes
            writes += 1
            if writes == 7:
                raise KeyboardInterrupt(point)
            return write(self, data)
        monkeypatch.setattr(gzip.GzipFile, "write", interrupted_write)

    with pytest.raises(KeyboardInterrupt, match=point):
        runner.execute(Path("data"), output, "development", offline=True)
    manifests = output / "manifests"
    failed = json.loads((manifests / "execution.failed.json").read_bytes())
    assert not failed["complete"] and failed["status"] == "interrupted"
    assert failed["executed_runs"] == int(point == "http_replay")
    assert not (manifests / "execution.json").exists()
    assert not (manifests / "evaluation.json").exists()
    assert list((output / "raw").rglob("*.failed.json"))
    before = {p.relative_to(output): hashlib.sha256(p.read_bytes()).digest()
              for p in output.rglob("*") if p.is_file()}
    with pytest.raises(FileExistsError, match="resume unsupported"):
        runner.execute(Path("data"), output, "development", offline=True)
    with pytest.raises((ValueError, OSError)):
        verify(output, profile="development", scope="raw")
    assert before == {p.relative_to(output): hashlib.sha256(p.read_bytes()).digest()
                      for p in output.rglob("*") if p.is_file()}

@pytest.mark.parametrize("policy", ["lru_all", "lru_twohit"])
def test_client_timeout_with_blocked_select_keeps_old_generation_until_drained(postgres, policy, record_property):
    from docs.qa.evidence.f1_2.check_reset_disconnect import check
    record_property("real_client_timeout", json.dumps(check(postgres, policy)))


def test_shutdown_drains_real_active_select_before_closing_pool(postgres):
    observed = Database(DBConfig.from_env())
    with running_http(ServiceConfig(), observed) as (client, runtime), ThreadPoolExecutor(max_workers=2) as tasks:
        before = sql_evidence(postgres)["calls"]
        with postgres.pool.connection() as admin, admin.transaction():
            admin.execute("LOCK TABLE items IN ACCESS EXCLUSIVE MODE")
            read = tasks.submit(client.get, "/items/a")
            wait_for(lambda: client.get("/stats").json()["active_requests"] == 1)
            close = tasks.submit(runtime.shutdown)
            wait_for(lambda: runtime.stats()["closing"])
            assert not close.done() and not observed.pool.closed
            assert client.get("/items/b").status_code == 503
        assert read.result(5).status_code == 200
        close.result(5)
        assert observed.pool.closed and runtime.stats()["active_requests"] == 0
        assert sql_evidence(postgres)["calls"] - before == 1


def test_real_invalid_control_input_preserves_generation_and_counters(postgres):
    with running_http(ServiceConfig()) as (client, _):
        before = client.get("/stats").json()
        config = asdict(ServiceConfig())
        assert client.post("/reset", json=dict(config, policy_name="unknown")).status_code == 422
        assert client.post("/reset", json=dict(config, budget_bytes=0)).status_code == 422
        assert client.post("/phase", json={"phase": "post"}).status_code == 409
        assert client.get("/items/%00").status_code == 422
        assert client.get("/stats").json() == before

def test_fresh_workload_seed_bytes_match_independent_sql_oracle(postgres, record_property):
    import csv

    root = Path("data")
    index = json.loads((root / "scenarios.json").read_bytes())
    keys = set()
    for row in index["descriptors"]:
        if row["layer"] != "db":
            continue
        with (root / row["workload_path"]).open(encoding="utf-8", newline="") as stream:
            keys.update(r["key"] for r in csv.DictReader(stream))
    assert len(keys) == 6896
    before = sql_evidence(postgres)["calls"]
    from cachepol.seeding import seed_items
    items, _ = seed_items(root)
    assert postgres.seed(items)["verified_rows"] == len(keys)
    assert postgres.seed(items)["inserted_rows"] == 0
    with postgres.pool.connection() as conn:
        observed = dict(conn.execute("SELECT key,payload FROM items WHERE key = ANY(%s)", (sorted(keys),)).fetchall())
    assert observed.keys() == keys
    assert all(value == hashlib.sha256(key.encode("utf-8")).digest() * 32 for key, value in observed.items())
    assert sql_evidence(postgres)["calls"] == before
    record_property("independent_workload_seed", json.dumps(dict(keys=len(keys), payload_bytes=sum(map(len, observed.values())),
                    workload_select_delta=0, byte_verified="independent SHA-256 prefix oracle")))

def test_timeout_cleanup_followed_by_identical_repeat_import(tmp_path):
    from cachepol.trace import acquire_prefix
    from tests.test_trace import CountingStream, source_for
    import httpx

    content = b"abcd"
    source = source_for(content)
    attempt = httpx.MockTransport(lambda request: httpx.Response(
        200, stream=CountingStream([b"a", httpx.ReadTimeout("local bounded QA timeout")])
    ))
    root = tmp_path / "source"
    with httpx.Client(transport=attempt) as client, pytest.raises(httpx.ReadTimeout):
        acquire_prefix(source, root, client=client, retries=0)
    assert not [p for p in root.rglob("*") if p.is_file()]
    fixture = tmp_path / "data.prefix"
    fixture.write_bytes(content)
    first = acquire_prefix(source, root, local_path=fixture, offline=True)
    receipt = first.with_suffix(".acquisition.json").read_bytes()
    assert acquire_prefix(source, root, local_path=fixture, offline=True) == first
    assert first.read_bytes() == content and first.with_suffix(".acquisition.json").read_bytes() == receipt
