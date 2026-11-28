from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
import json
from pathlib import Path
import subprocess
import threading
from urllib.parse import quote

import httpx
import psycopg
import pytest

from cachepol.db import Database, DBConfig, PayloadIntegrityError, ReadFailure
from cachepol.payloads import payload_for_key
from cachepol.service import ServiceConfig
from tests.reference_policy import ReferencePolicy
from tests.service_support import running_http, sql_evidence
from tests.simulator_support import ROOT, POLICIES, fixture, read_json, read_log


@pytest.fixture(scope="module")
def postgres():
    # Required real integration. Unavailable Docker/database FAILS, never skips.
    if not (ROOT/".env").exists():
        subprocess.run([str(ROOT/".venv/Scripts/python.exe"), "scripts/local_db.py", "init-env"], cwd=ROOT, check=True)
    subprocess.run(["docker", "compose", "config", "--quiet"], cwd=ROOT, check=True, capture_output=True)
    subprocess.run(["docker", "compose", "up", "-d", "--wait", "postgres"], cwd=ROOT, check=True, capture_output=True)
    db = Database(DBConfig.from_env())
    try:
        db.open()
        db.initialize()
        db.seed({k: payload_for_key(k) for k in ["a", "b", "x", "y", "qa:concurrent", "qa:corrupt", "qa:conflict",
                                                  "ế🙂", "a/b", "/leading/", "a?b#c", "%2F", "x% y", "' OR 1=1; --"]})
        yield db
    finally:
        db.close()


def test_real_schema_version_seed_integrity_and_administrative_exclusion(postgres):
    assert postgres.health()
    with postgres.pool.connection() as conn:
        assert conn.execute("SHOW server_version").fetchone()[0].startswith("16.15")
        assert conn.execute("SHOW server_encoding").fetchone()[0] == "UTF8"
        assert conn.execute("SHOW shared_preload_libraries").fetchone()[0] == "pg_stat_statements"
    items = {k: payload_for_key(k) for k in ["qa:idempotent", "qa:new"]}
    first = postgres.seed(items)
    second = postgres.seed(items)
    assert first["verified_rows"] == second["verified_rows"] == 2
    assert second["inserted_rows"] == 0
    before = postgres.counters()
    evidence = sql_evidence(postgres)
    warm = postgres.prewarm()
    assert warm["rows"] >= 2 and warm["payload_bytes"] == 1024*warm["rows"]
    assert postgres.counters() == before
    assert sql_evidence(postgres)["calls"] == evidence["calls"]
    with postgres.pool.connection() as conn:
        assert bytes(conn.execute("SELECT payload,key FROM items WHERE key=%s", ("qa:new",)).fetchone()[0]) == items["qa:new"]


def test_real_seed_conflict_rolls_back_and_preserves_corruption_evidence(postgres):
    with postgres.pool.connection() as conn:
        conn.execute("UPDATE items SET payload=%s WHERE key=%s", (b"corrupt", "qa:conflict"))
    try:
        with pytest.raises(PayloadIntegrityError, match="conflicts"):
            postgres.seed({"qa:conflict": payload_for_key("qa:conflict"), "qa:must-rollback": payload_for_key("qa:must-rollback")})
        with postgres.pool.connection() as conn:
            assert conn.execute("SELECT count(*) FROM items WHERE key=%s", ("qa:must-rollback",)).fetchone() == (0,)
    finally:
        with postgres.pool.connection() as conn:
            conn.execute("UPDATE items SET payload=%s WHERE key=%s", (payload_for_key("qa:conflict"), "qa:conflict"))


@pytest.mark.parametrize("name", POLICIES)
@pytest.mark.parametrize("label,budget,phases", [
    ("original", 2500, dict(warmup=list("aa"), pre=list("bb"), scan=list("xy"), post=list("abab"))),
    ("counterexample", 2200, dict(warmup=list("aa"), pre=list("bb"), scan=list("aa"), post=list("bb"))),
])
def test_actual_http_simulator_oracle_and_postgres_statement_parity(postgres, tmp_path, name, label, budget, phases):
    scenario, requests, folder, simulated = fixture(tmp_path, phases, budget=budget, policy=name)
    logs = read_log(folder/"requests.jsonl.gz")
    snapshots = read_json(folder/"snapshots.json")
    oracle = ReferencePolicy(name, budget)
    with running_http(ServiceConfig(policy_name=name, budget_bytes=budget)) as (client, runtime):
        before = sql_evidence(postgres)
        cursor = 0
        for phase in ("warmup", "pre", "scan", "post"):
            control = client.post("/phase", json=dict(phase=phase))
            assert control.status_code == 200
            for key in phases[phase]:
                response = client.get("/items/"+quote(key, safe=""))
                expected_hit, value = oracle.lookup(key)
                if not expected_hit:
                    oracle.complete_miss(key, payload_for_key(key))
                assert response.status_code == 200 and response.content == payload_for_key(key)
                assert (response.headers["X-Cache"] == "HIT") == logs[cursor]["hit"] == expected_hit
                assert int(response.headers["X-DB-Select-Attempted"]) == int(not expected_hit)
                cursor += 1
            stats = client.get("/stats").json()
            assert {k: stats[k] for k in oracle.snapshot()} == snapshots["after_"+phase] == oracle.snapshot()
        finished = client.post("/phase", json=dict(phase="done")).json()
        stats = client.get("/stats").json()
        after = sql_evidence(postgres)
        assert after["calls"]-before["calls"] == simulated["scientific"]["totals"]["all"]["misses"]
        assert stats["db_select_ok"] == stats["db_select_attempts"] == stats["completed_misses"] == stats["misses"]
        for phase in phases:
            actual = finished["phase_history"][phase]
            expected = simulated["phase_summaries"][phase]
            assert actual["policy_deltas"]["hits"] == expected["hits"]
            assert actual["policy_deltas"]["misses"] == expected["misses"]
            assert actual["database_deltas"]["db_select_ok"] == expected["modeled_backend_reads"]
            assert actual["peak_logical_bytes"] == expected["peak_logical_bytes"]
        assert sum(finished["phase_history"][p]["database_deltas"]["db_select_ok"] for p in ("pre", "scan", "post")) == simulated["scientific"]["totals"]["measured"]["misses"]
        saved = stats.copy()
        assert client.get("/health").status_code == 200
        assert client.post("/prewarm").status_code == 200
        assert client.get("/stats").json() == saved
        assert sql_evidence(postgres)["calls"] == after["calls"]
        assert client.post("/reset", json=asdict(ServiceConfig(policy_name=name, budget_bytes=budget))).status_code == 200
        reset = client.get("/stats").json()
        assert reset["requests"] == reset["db_select_attempts"] == 0
        assert reset["resident_keys"] == reset["ghost_keys"] == []


@pytest.mark.parametrize("key", ["ế🙂", "a/b", "/leading/", "a?b#c", "%2F", "x% y", "' OR 1=1; --"])
def test_real_url_encoding_preserves_database_key_identity(postgres, key):
    with running_http() as (client, runtime):
        before = sql_evidence(postgres)
        a, b = [client.get("/items/"+quote(key, safe="")) for _ in range(2)]
        assert a.status_code == b.status_code == 200
        assert a.content == b.content == payload_for_key(key)
        assert a.headers["X-Cache"] == "MISS" and b.headers["X-Cache"] == "HIT"
        assert runtime.stats()["resident_keys"] == [key]
        assert sql_evidence(postgres)["calls"]-before["calls"] == 1


def test_real_missing_and_corrupt_rows_no_completion(postgres):
    with running_http(ServiceConfig(policy_name="lru_twohit")) as (client, runtime):
        before = sql_evidence(postgres)
        assert client.get("/items/qa:missing").status_code == 404
        with postgres.pool.connection() as conn:
            conn.execute("UPDATE items SET payload=%s WHERE key=%s", (b"wrong", "qa:corrupt"))
        try:
            response = client.get("/items/qa:corrupt")
            assert response.status_code == 502
            assert response.headers["X-DB-Select-Ok"] == "1"
        finally:
            with postgres.pool.connection() as conn:
                conn.execute("UPDATE items SET payload=%s WHERE key=%s", (payload_for_key("qa:corrupt"), "qa:corrupt"))
        stats = runtime.stats()
        assert stats["db_select_attempts"] == stats["db_select_ok"] == 2
        assert stats["missing_rows"] == 1 and stats["payload_integrity_errors"] == 1
        assert stats["completed_misses"] == stats["admissions"] == stats["admission_rejects"] == 0
        assert stats["ghost_keys"] == [] and stats["http_errors"] == stats["failed_misses"] == 2
        after = sql_evidence(postgres)
        assert after["calls"]-before["calls"] == 2 and after["rows"]-before["rows"] == 1


def test_actual_query_failure_and_recovery_without_admission(postgres, record_property):
    # Connection's fixed QA-only search_path excludes items, producing real 42P01.
    db = Database(DBConfig.from_env())
    with running_http(ServiceConfig(policy_name="lru_twohit"), db) as (client, runtime):
        held = [db.pool.getconn(), db.pool.getconn()]
        try:
            for conn in held:
                conn.execute("SET search_path TO pg_catalog")
        finally:
            for conn in held:
                db.pool.putconn(conn)
        response = client.get("/items/a")
        assert response.status_code == 503 and response.json()["error"]["code"] == "database_query"
        stats = runtime.stats()
        assert stats["db_select_attempts"] == stats["query_errors"] == stats["db_errors"] == 1
        assert stats["db_select_ok"] == stats["completed_misses"] == stats["admission_rejects"] == 0
        assert stats["ghost_keys"] == []
        assert response.headers["X-DB-Select-Attempted"] == "1"
        with pytest.raises(ReadFailure) as caught:
            db.read("a")  # separate explicit QA call to retain actual server SQLSTATE
        assert caught.value.__cause__.sqlstate == "42P01"
        record_property("actual_postgres_sqlstate", caught.value.__cause__.sqlstate)


def test_actual_connection_failure_without_select_boundary(postgres):
    db = Database(DBConfig.from_env())
    with running_http(ServiceConfig(policy_name="lru_twohit"), db) as (client, runtime):
        db.close()  # real pool unavailability after successful startup; no mocks
        response = client.get("/items/a")
        assert response.status_code == 503
        assert client.get("/health").status_code == 503
        stats = runtime.stats()
        assert stats["connection_errors"] == stats["db_errors"] == 1
        assert stats["db_select_attempts"] == stats["db_select_ok"] == stats["completed_misses"] == 0
        assert stats["ghost_keys"] == []
    # Separate actual refused TCP connection, bounded synchronous libpq connect.
    with pytest.raises(psycopg.OperationalError):
        psycopg.connect(DBConfig(password="unit-placeholder", port=1, timeout_s=1).conninfo())


@pytest.mark.parametrize("name", POLICIES)
def test_real_concurrent_sql_completions_reset_and_stats(postgres, name):
    with running_http(ServiceConfig(policy_name=name)) as (client, runtime):
        # Real PG row lock holds SELECT behind QA ACCESS EXCLUSIVE table lock.
        with postgres.pool.connection() as blocker:
            with blocker.transaction():
                blocker.execute("LOCK TABLE items IN ACCESS EXCLUSIVE MODE")
                before = sql_evidence(postgres)
                executor = ThreadPoolExecutor(max_workers=3)
                futures = [executor.submit(client.get, "/items/qa:concurrent") for _ in range(3)]
                try:
                    # Active polling is QA control only; no artificial service delay.
                    for _ in range(200):
                        stats = client.get("/stats").json()
                        if stats["active_requests"] == 3:
                            break
                        threading.Event().wait(.005)
                    assert stats["active_requests"] == 3
                    assert client.post("/reset", json=asdict(ServiceConfig())).status_code == 409
                    assert client.post("/phase", json=dict(phase="warmup")).status_code == 409
                except BaseException:
                    # Release lock before executor joins to avoid a test deadlock.
                    blocker.rollback()
                    executor.shutdown(wait=True)
                    raise
        responses = [f.result(10) for f in futures]
        executor.shutdown(wait=True)
        assert all(r.status_code == 200 and r.headers["X-Cache"] == "MISS" for r in responses)
        stats = runtime.stats()
        assert stats["requests"] == stats["completed_misses"] == stats["db_select_ok"] == 3
        assert stats["admissions"] == 1 and stats["duplicate_completions"] == (1 if name == "lru_twohit" else 2)
        assert stats["ghost_keys"] == []
        assert sql_evidence(postgres)["calls"]-before["calls"] == 3


def test_real_postgres_stopped_http_error_then_restart(postgres):
    with running_http(ServiceConfig(policy_name="lru_twohit")) as (client, runtime):
        try:
            subprocess.run(["docker", "compose", "stop", "postgres"], cwd=ROOT, check=True, capture_output=True)
            response = client.get("/items/a")
            assert response.status_code == 503
            assert client.get("/health").status_code == 503
            stats = runtime.stats()
            assert stats["db_errors"] == stats["http_errors"] == stats["failed_misses"] == 1
            assert stats["completed_misses"] == stats["admission_rejects"] == 0
            assert stats["ghost_keys"] == stats["resident_keys"] == []
        finally:
            subprocess.run(["docker", "compose", "up", "-d", "--wait", "postgres"], cwd=ROOT, check=True, capture_output=True)
            # Administrative pool repair after intentional server outage, not a read retry.
            postgres.pool.check()
            postgres.pool.wait(timeout=10)
