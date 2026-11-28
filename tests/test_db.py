from contextlib import contextmanager
from dataclasses import replace
from unittest.mock import MagicMock

import psycopg
import pytest
from psycopg_pool import PoolClosed, PoolTimeout

from cachepol.db import (DBConfig, Database, PayloadIntegrityError, READ_SQL,
                         ReadFailure, local_environment, validate_key)
from cachepol.payloads import payload_for_key


@pytest.fixture
def mocked():
    factory = MagicMock()
    pool = factory.return_value
    conn = pool.connection.return_value.__enter__.return_value
    db = Database(DBConfig(password="unit-placeholder"), pool_factory=factory)
    return db, conn, pool, factory


def test_pool_fixed_configuration_and_cleanup(mocked):
    db, conn, pool, factory = mocked
    kwargs = factory.call_args.kwargs
    assert kwargs["min_size"] == kwargs["max_size"] == 2
    assert kwargs["open"] is False and kwargs["kwargs"]["autocommit"] is True
    db.open()
    pool.open.assert_called_once_with(wait=True, timeout=3)
    db.close()
    pool.close.assert_called_once()
    assert "unit-placeholder" not in repr(db.config)


@pytest.mark.parametrize("value", [b"a", memoryview(b"abc")])
def test_parameterized_read_and_actual_boundary(mocked, value):
    db, conn, pool, factory = mocked
    key = "unicode:ế🙂/' OR 1=1; -- ?#%"

    def execute(sql, parameters):
        assert sql == READ_SQL and parameters == (key,)
        assert db.counters()["db_select_attempts"] == 1
        result = MagicMock()
        result.fetchone.return_value = (value,)
        return result

    conn.execute.side_effect = execute
    result = db.read(key)
    assert result.payload == bytes(value) and result.query_ms >= 0
    assert db.counters() == dict(db_select_attempts=1, db_select_ok=1, db_errors=0,
                                 connection_errors=0, query_errors=0, missing_rows=0)
    pool.connection.return_value.__exit__.assert_called_once()


def test_missing_row_is_successful_sql(mocked):
    db, conn, _, _ = mocked
    conn.execute.return_value.fetchone.return_value = None
    assert db.read("absent").payload is None
    assert db.counters()["db_select_ok"] == db.counters()["missing_rows"] == 1


def test_query_failure_no_retry_and_cleanup(mocked):
    db, conn, pool, _ = mocked
    conn.execute.side_effect = psycopg.errors.UndefinedTable("unit failure")
    with pytest.raises(ReadFailure) as caught:
        db.read("a")
    assert caught.value.kind == "query" and caught.value.query_ms >= 0
    assert conn.execute.call_count == 1
    assert db.counters()["db_errors"] == db.counters()["query_errors"] == 1
    assert db.counters()["db_select_attempts"] == 1 and db.counters()["db_select_ok"] == 0
    pool.connection.return_value.__exit__.assert_called_once()


@pytest.mark.parametrize("error", [psycopg.OperationalError("connection"), PoolTimeout("pool"), PoolClosed("closed")])
def test_connection_failures_do_not_claim_execution(mocked, error):
    db, conn, pool, _ = mocked
    pool.connection.return_value.__enter__.side_effect = error
    with pytest.raises(ReadFailure) as caught:
        db.read("a")
    assert caught.value.kind == "connection" and caught.value.query_ms is None
    assert db.counters()["db_select_attempts"] == db.counters()["db_select_ok"] == 0
    assert db.counters()["db_errors"] == db.counters()["connection_errors"] == 1
    conn.execute.assert_not_called()


def test_invalid_binary_row_is_not_silently_converted(mocked):
    db, conn, _, _ = mocked
    conn.execute.return_value.fetchone.return_value = ("text",)
    with pytest.raises(PayloadIntegrityError) as caught:
        db.read("a")
    assert db.counters()["db_select_ok"] == 1
    assert caught.value.attempted and caught.value.select_ok and caught.value.query_ms >= 0


def test_connection_cleanup_failure_retains_actual_sql_evidence(mocked):
    db, conn, pool, _ = mocked
    conn.execute.return_value.fetchone.return_value = (b"value",)
    pool.connection.return_value.__exit__.side_effect = psycopg.OperationalError("cleanup failed")
    with pytest.raises(ReadFailure) as caught:
        db.read("a")
    assert caught.value.kind == "connection" and caught.value.attempted and caught.value.select_ok
    assert caught.value.query_ms >= 0
    assert db.counters()["db_select_attempts"] == db.counters()["db_select_ok"] == 1


def test_health_schema_seed_prewarm_excluded_from_counters(mocked):
    db, conn, _, _ = mocked
    conn.execute.return_value.fetchone.return_value = (1,)
    assert db.health()
    db.initialize()
    before = db.counters()
    db.reset_counters()
    assert not any(before.values()) and not any(db.counters().values())


@pytest.mark.parametrize("key", ["", "\x00", "a\x00b", "x"*1025, "\ud800", None])
def test_invalid_keys_never_query(mocked, key):
    db, conn, _, _ = mocked
    with pytest.raises(ValueError):
        db.read(key)
    conn.execute.assert_not_called()
    assert not any(db.counters().values())


@pytest.mark.parametrize("changes", [dict(password=""), dict(port=True), dict(port=0), dict(pool_size=False),
                                     dict(pool_size=0), dict(timeout_s=0), dict(timeout_s=float("nan")),
                                     dict(timeout_s=True), dict(host=""), dict(user="x\x00")])
def test_invalid_connection_config(changes):
    with pytest.raises((ValueError, TypeError)):
        DBConfig(**(dict(password="unit-placeholder") | changes))


def test_environment_precedence_and_no_global_mutation(tmp_path, monkeypatch):
    path = tmp_path/".env"
    path.write_text("# local\nCACHEPOL_DB_PASSWORD=file-placeholder\nCACHEPOL_DB_PORT=55435\n", encoding="utf-8")
    monkeypatch.setenv("CACHEPOL_DB_PASSWORD", "env-placeholder")
    monkeypatch.delenv("CACHEPOL_DB_PORT", raising=False)
    env = local_environment(path)
    assert DBConfig.from_env(env).password == "env-placeholder"
    assert DBConfig.from_env(env).port == 55435
    path.write_text("UNKNOWN=example\n", encoding="utf-8")
    with pytest.raises(ValueError):
        local_environment(path)


def test_seed_rejects_bad_payload_before_any_sql(mocked):
    db, conn, _, _ = mocked
    with pytest.raises(PayloadIntegrityError):
        db.seed({"a": b"wrong"})
    conn.execute.assert_not_called()


def test_seed_conflict_raises_inside_transaction(mocked):
    db, conn, _, _ = mocked
    conn.execute.return_value.fetchone.return_value = ("a",)
    with pytest.raises(PayloadIntegrityError, match="conflicts"):
        db.seed({"a": payload_for_key("a")})
    assert conn.transaction.return_value.__exit__.call_args.args[0] is PayloadIntegrityError
    assert not any(db.counters().values())
