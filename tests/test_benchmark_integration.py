import hashlib
import json
from pathlib import Path
import secrets
import time

import pytest

from cachepol import driver
from cachepol.contracts import validate_record
from cachepol.evidence import verify
from cachepol.simulator import _read_requests, _execute_replay, _input_provenance
from cachepol.storage import sha256_file
from measure.runner import postgres_up
from tests.simulator_support import ROOT, read_json, read_log


@pytest.fixture(scope="module")
def parity_root():
    postgres_up()  # Real Compose mandatory. No skip/mocked transport.
    root = ROOT/"data/s5-development"/("pytest-parity-"+secrets.token_hex(6))
    root.mkdir(parents=True)
    return root  # preserved, not a pytest temporary directory


@pytest.mark.parametrize("fraction", [0, .25])
@pytest.mark.parametrize("policy", ["lru_all", "lru_twohit"])
def test_full_12000_simulator_http_postgres_parity(parity_root, fraction, policy, record_property):
    descriptor = next(d for d in read_json(ROOT/"data/scenarios.json")["descriptors"] if d["layer"] == "db" and d["scan_fraction"] == fraction)
    path = ROOT/"data"/descriptor["workload_path"]
    case = parity_root/descriptor["scenario_id"]/policy
    rows = _read_requests(path, descriptor)
    provenance, control = _input_provenance(descriptor, path)
    # Explicit DB-length model adapter, same S3 primitive; not a fabricated SIM descriptor.
    modeled = _execute_replay(descriptor, rows, policy, 1, case/"model", fixture_only=True, matched_control=control)
    started = time.perf_counter()
    actual = driver.run(descriptor, path, policy, 1, case/"http")
    elapsed = time.perf_counter()-started
    validate_record("run", actual)
    bundle = (case/"http"/actual["request_log"]).parent
    storage = verify(bundle)
    http_rows, model_rows = read_log(bundle/"requests.jsonl.gz"), read_log(case/"model/requests.jsonl.gz")
    outcomes = read_log(bundle/"outcomes.jsonl.gz")
    assert len(http_rows) == len(model_rows) == len(outcomes) == 12000
    for a, b, outcome in zip(http_rows, model_rows, outcomes, strict=True):
        validate_record("request", a)
        assert (a["seq"], a["phase"], a["key"], a["hit"]) == (b["seq"], b["phase"], b["key"], b["hit"])
        assert a["status"] == 200 and outcome["success"] and outcome["payload_integrity_ok"]
        assert a["db_select_attempted"] == a["db_select_ok"] == (not a["hit"])
        assert a["latency_ms"] == (a["end_ns"]-a["start_ns"])/1e6
    snapshots = read_json(bundle/"snapshots.json")
    assert snapshots == read_json(case/"model/snapshots.json")
    for phase in ("warmup", "pre", "scan", "post"):
        a, b = actual["phase_summaries"][phase], modeled["phase_summaries"][phase]
        for key in ("request_count", "hits", "misses", "admissions", "rejects", "admission_rejects_first_touch", "resident_evictions", "evicted_bytes", "ghost_evictions", "ghost_evicted_bytes", "peak_logical_bytes", "requested_bytes", "hit_bytes"):
            assert a[key] == b[key]
        assert a["db_select_ok"] == a["db_select_attempts"] == b["modeled_backend_reads"]
    metrics = read_json(bundle/"metrics.json")
    assert metrics["hot_set"] == modeled["scientific"]["hot_set"]
    windows = read_json(bundle/"windows.json")
    assert windows["windows"] == read_json(case/"model/windows.json")["windows"]
    assert len(windows["windows"]) == 30 and windows["matched_control"]["scenario_id"].endswith("s00")
    assert metrics["totals"]["measured"]["request_count"] == 10000
    assert metrics["totals"]["measured"]["db_select_ok"] == modeled["scientific"]["totals"]["measured"]["misses"]
    assert actual["recovery"] is None and actual["unavailable_reasons"]["recovery"]
    lifecycle = read_json(bundle/"lifecycle.json")
    assert lifecycle["empty_after_prewarm"]["requests"] == 0
    assert actual["system_measurements"]["postgres_version"].startswith("PostgreSQL 16.15")
    proof = dict(scenario_id=descriptor["scenario_id"], policy=policy, requests=12000, measured_requests=10000,
                 modeled_misses=modeled["scientific"]["totals"]["all"]["misses"],
                 actual_select_ok=metrics["totals"]["all"]["db_select_ok"],
                 measured_select_ok=metrics["totals"]["measured"]["db_select_ok"],
                 elapsed_run_s=elapsed, measured_wall_s=actual["measured_wall_s"],
                 output_path=case.relative_to(ROOT).as_posix(), phase_summaries=actual["phase_summaries"],
                 raw_bytes=sum(p.stat().st_size for p in bundle.iterdir())+bundle.with_suffix(".json").stat().st_size,
                 stored_bytes=sum(f["stored_bytes"] for f in storage["files"].values()),
                 logical_bytes=sum(f["logical_bytes"] for f in storage["files"].values()),
                 hit_sequence_sha256=hashlib.sha256(bytes(int(r["hit"]) for r in http_rows)).hexdigest(),
                 request_log_sha256=sha256_file(bundle/"requests.jsonl.gz"),
                 independent_sql=read_json(bundle/"sql.json"), prewarm=lifecycle["prewarm"],
                 evidence_class="DEVELOPMENT_ONLY", parity="PASS")
    record_property("full_db_parity", json.dumps(proof, separators=(",", ":")))
    with pytest.raises(FileExistsError): driver.run(descriptor, path, policy, 1, case/"http")
