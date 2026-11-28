import asyncio
import gzip
import hashlib
import json
from pathlib import Path

import httpx
import pytest

from cachepol import driver as d
from cachepol.contracts import validate_record
from cachepol.evidence import inventory, jsonl_writer, seal, verify
from cachepol.execution import Attempt
from cachepol.payloads import payload_for_key
from cachepol.service import create_app
from cachepol.simulator import _Request
from tests.test_service import StubDB
from tests.simulator_support import read_json, read_log


@pytest.mark.parametrize("hit", [True, False])
def test_dispatch_actual_response_headers_payload_and_clock(hit, monkeypatch):
    calls, clock = [], []

    def now():
        clock.append(1)
        return 1000 if len(clock) == 1 else 1201000

    async def transport(request):
        assert len(clock) == 1
        calls.append(request.url.raw_path)
        return httpx.Response(200, content=payload_for_key("a/b?%2F"), headers={
            "X-Cache": "HIT" if hit else "MISS", "X-DB-Select-Attempted": "0" if hit else "1",
            "X-DB-Select-Ok": "0" if hit else "1", "X-Service-Ms": ".4", **({} if hit else {"X-DB-Query-Ms": ".2"})})

    monkeypatch.setattr(d.time, "perf_counter_ns", now)
    async def execute():
        async with httpx.AsyncClient(transport=httpx.MockTransport(transport), base_url="http://unit") as client:
            return await d._dispatch(client, _Request(0, "warmup", "a/b?%2F", 1024, 0))
    record, detail = asyncio.run(execute())
    validate_record("request", record)
    assert len(calls) == 1 and calls[0] == b"/items/a%2Fb%3F%252F"
    assert detail["success"] and detail["payload_integrity_ok"]
    assert record["scheduled_ns"] == record["start_ns"] == 1000
    assert record["end_ns"] == 1201000 and record["latency_ms"] == record["http_roundtrip_ms"] == 1.2
    assert record["hit"] is hit and record["service_ms"] == .4
    assert record["db_query_ms"] == (None if hit else .2)


@pytest.mark.parametrize("kind", ["timeout", "network", "http", "payload", "cache_header", "sql_header", "timing", "interrupt"])
def test_terminal_errors_not_retried_or_inferred(kind, monkeypatch):
    calls = []
    async def transport(request):
        calls.append(1)
        if kind == "timeout": raise httpx.ReadTimeout("unit")
        if kind == "network": raise httpx.ConnectError("unit")
        if kind == "interrupt": raise asyncio.CancelledError
        headers = {"X-Cache": "MISS", "X-DB-Select-Attempted": "1", "X-DB-Select-Ok": "1"}
        if kind == "cache_header": headers["X-Cache"] = "unexpected"
        if kind == "sql_header": headers.pop("X-DB-Select-Ok")
        if kind == "timing": headers["X-Service-Ms"] = "NaN"
        return httpx.Response(503 if kind == "http" else 200, content=b"corrupt" if kind == "payload" else payload_for_key("a"), headers=headers)
    async def execute():
        async with httpx.AsyncClient(transport=httpx.MockTransport(transport), base_url="http://unit") as client:
            return await d._dispatch(client, _Request(0, "pre", "a", 1024, 0))
    record, detail = asyncio.run(execute())
    validate_record("request", record)
    assert len(calls) == 1 and not detail["success"] and detail["errors"]
    if kind in ("timeout", "network", "interrupt", "cache_header"):
        assert record["hit"] is None


def test_total_deadline_even_when_transport_never_returns(monkeypatch):
    monkeypatch.setitem(d.HTTP_CONFIG, "request_deadline_s", .01)
    async def transport(request):
        await asyncio.Event().wait()
    async def execute():
        async with httpx.AsyncClient(transport=httpx.MockTransport(transport), base_url="http://unit") as client:
            return await d._dispatch(client, _Request(0, "pre", "a", 1024, 0))
    record, detail = asyncio.run(execute())
    assert detail["errors"] == ["timeout"] and record["status"] is None


def tiny_case(tmp_path, name="lru_all", *, broken=False):
    scenario = dict(scenario_id="tiny-unit", budget_bytes=2500, ghost_fraction=.1, ghost_reserve_bytes=250,
                    recovery_window=2, phase_lengths=dict(warmup=2, pre=2, scan=2, post=4))
    rows = [_Request(i, phase, key, 1024, 0) for i, (phase, key) in enumerate(
        [(p, k) for p, keys in zip(d.PHASES, ("aa", "bb", "xy", "abab"), strict=True) for k in keys])]
    db = StubDB()
    db.corrupt = broken
    app = create_app(database=db)
    async def execute():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app, client=("127.0.0.1", 1)), base_url="http://unit") as client:
                return await d._replay_db(scenario, rows, name, 1, client, tmp_path,
                                         lambda: dict(calls=db.ok), fixture_only=True)
    return execute, db


@pytest.mark.parametrize("name,total,measured", [("lru_all", 6, 5), ("lru_twohit", 6, 4), ("lfu_all", 5, 4)])
def test_serial_phase_accounting_and_warmup_exclusion(tmp_path, name, total, measured):
    execute, db = tiny_case(tmp_path, name)
    result = asyncio.run(execute())
    logs = read_log(tmp_path/"requests.jsonl.gz")
    assert [r["seq"] for r in logs] == list(range(10))
    assert result["metrics"]["totals"]["all"]["db_select_ok"] == total
    assert result["metrics"]["totals"]["measured"]["db_select_ok"] == measured
    assert result["metrics"]["totals"]["measured"]["request_count"] == 8
    assert read_json(tmp_path/"snapshots.json")["after_post"]["requests"] == 10
    for phase in d.PHASES:
        summary = result["phase_summaries"][phase]
        validate_record("phase_summary", summary)
        assert summary["wall_start_ns"] == next(r["start_ns"] for r in logs if r["phase"] == phase)
        assert summary["wall_end_ns"] == [r for r in logs if r["phase"] == phase][-1]["end_ns"]
        assert summary["duration_s"] == (summary["wall_end_ns"]-summary["wall_start_ns"])/1e9
        assert summary["modeled_backend_reads"] is None


def test_failed_request_preserved_and_stops_further_dispatch(tmp_path):
    execute, db = tiny_case(tmp_path, broken=True)
    with pytest.raises(d.ReplayFailure): asyncio.run(execute())
    assert len(read_log(tmp_path/"requests.jsonl.gz")) == 1
    assert read_json(tmp_path/"progress.json")["issued_requests"] == 1
    assert not read_log(tmp_path/"outcomes.jsonl.gz")[0]["success"]
    assert db.count == 1


@pytest.mark.parametrize("error", [RuntimeError, KeyboardInterrupt])
def test_attempt_preserves_partial_and_blocks_reuse(tmp_path, error):
    with pytest.raises(error):
        with Attempt(tmp_path, "db", "case", "lru_all", 1) as attempt:
            with jsonl_writer(attempt.folder/"requests.jsonl.gz") as log:
                log(dict(seq=0))
                raise error()
    parent = tmp_path/"raw/db/case/lru_all"
    failure = read_json(parent/"run_1.failed.json")
    assert failure["status"] == ("interrupted" if error is KeyboardInterrupt else "failed")
    assert not (parent/"run_1.json").exists()
    assert read_log(tmp_path/failure["partial_path"]/"requests.jsonl.gz") == [dict(seq=0)]
    with pytest.raises(FileExistsError):
        with Attempt(tmp_path, "db", "case", "lru_all", 1): pass


def test_storage_lossless_streaming_and_corruption(tmp_path):
    rows = [dict(seq=i, latency_ms=1.23456789012345, key="ế🙂") for i in range(100)]
    path = tmp_path/"requests.jsonl.gz"
    with jsonl_writer(path) as write:
        for row in rows: write(row)
    entries = seal(tmp_path)
    assert entries["requests.jsonl.gz"]["records"] == 100
    assert read_log(path) == rows
    with gzip.open(path, "rb") as stream:
        raw = stream.read()
    assert entries["requests.jsonl.gz"]["logical_sha256"] == hashlib.sha256(raw).hexdigest()
    verify(tmp_path)
    original = path.read_bytes()
    path.write_bytes(original[:-5])
    with pytest.raises((EOFError, OSError, ValueError)): verify(tmp_path)
    path.write_bytes(original)
    changed = bytearray(original)
    changed[-8] ^= 1
    path.write_bytes(changed)
    with pytest.raises((EOFError, OSError, ValueError)): verify(tmp_path)


def test_percentiles_nearest_rank_and_no_samples():
    assert d._percentile([5, 1, 4, 2, 3], .95) == 5
    assert d._percentile([], .95) is None


@pytest.mark.parametrize("kind", ["layer", "policy", "repeat", "budget", "checksum"])
def test_public_validation_before_database_or_output(tmp_path, monkeypatch, kind):
    from tests.simulator_support import ROOT
    descriptor = next(s for s in read_json(ROOT/"data/scenarios.json")["descriptors"] if s["layer"] == "db").copy()
    policy, repeat = "lru_all", 1
    if kind == "layer": descriptor["layer"] = "sim"
    if kind == "policy": policy = "lfu_all"
    if kind == "repeat": repeat = True
    if kind == "budget": descriptor["budget_bytes"] = 0
    if kind == "checksum": descriptor["workload_sha256"] = "0"*64
    monkeypatch.setattr(d, "Database", lambda *a, **k: pytest.fail("invalid input opened database"))
    with pytest.raises(Exception):
        d.run(descriptor, ROOT/"data"/descriptor["workload_path"], policy, repeat, tmp_path/"out")
    assert not (tmp_path/"out").exists()


def test_publication_failure_keeps_promoted_bundle(tmp_path, monkeypatch):
    import cachepol.execution as ex
    original = ex.write_json
    def fail_summary(path, value):
        if path.name == "run_1.json": raise OSError("injected publication failure")
        return original(path, value)
    monkeypatch.setattr(ex, "write_json", fail_summary)
    with pytest.raises(OSError):
        with Attempt(tmp_path, "db", "case", "lru_all", 1) as attempt:
            (attempt.folder/"raw.txt").write_bytes(b"preserve")
            attempt.complete(dict(status="ok"))
    parent = tmp_path/"raw/db/case/lru_all"
    assert not (parent/"run_1.json").exists()
    assert (parent/"run_1/raw.txt").read_bytes() == b"preserve"
    assert read_json(parent/"run_1.failed.json")["completed_marker"] is False


def test_reservation_race_never_creates_failure_for_existing_winner(tmp_path, monkeypatch):
    import cachepol.execution as ex
    original = ex.os.open
    parent = tmp_path/"raw/db/case/lru_all"
    def publish_before_reservation(path, *args):
        (parent/"run_1").mkdir()
        return original(path, *args)
    monkeypatch.setattr(ex.os, "open", publish_before_reservation)
    with pytest.raises(FileExistsError):
        with Attempt(tmp_path, "db", "case", "lru_all", 1): pass
    assert (parent/"run_1").is_dir() and not (parent/"run_1.failed.json").exists()
    assert not list(parent.glob("*.partial")) and not (parent/".run_1.lock").exists()
