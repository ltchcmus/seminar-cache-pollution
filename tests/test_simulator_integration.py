import copy
import hashlib
import inspect
import json
from pathlib import Path

import pytest
from jsonschema import ValidationError

from cachepol import simulator as sim
from cachepol import workload as w
from cachepol.contracts import validate_record
from cachepol.storage import sha256_file
from tests.simulator_support import ROOT, read_json, read_log


@pytest.fixture(scope="module")
def core_input(tmp_path_factory):
    """S2 generates inputs; expectations are checked independently of its code."""
    root = tmp_path_factory.mktemp("synthetic-core-input")
    descriptor = copy.deepcopy(read_json(ROOT/"data/scenarios.json")["descriptors"][2])
    base = [dict(seq=i, key=f"real:cluster052:key{i % 40}") for i in range(60000)]
    descriptor.update(w.budget_fields(base, descriptor["capacity_fraction"]))
    descriptor["scenario_id"] = "synthetic-development-core"
    permutation = w.scan_permutation(10000, descriptor["seed"])
    positions = w.selected_positions(permutation, .25)
    path = root/descriptor["workload_path"]
    path.parent.mkdir(parents=True)
    descriptor["workload_sha256"] = w._write_workload(path, w.generate_rows(
        base, "cluster052", "sim", descriptor["phase_lengths"], positions, descriptor["seed"]))
    return descriptor, path


def test_public_core_run_schema_integrity_and_determinism(core_input, tmp_path):
    descriptor, path = core_input
    a = sim.run(descriptor, path, "lru_twohit", 1, tmp_path/"a")
    b = sim.run(descriptor, path, "lru_twohit", 1, tmp_path/"b")
    assert list(inspect.signature(sim.run).parameters) == ["scenario", "workload_path", "policy_name", "repeat", "output_dir"]
    for root, manifest in ((tmp_path/"a", a), (tmp_path/"b", b)):
        validate_record("run", manifest)
        assert manifest["status"] == "ok" and manifest["fixture_only"] is False
        assert manifest["recovery"] is None and manifest["unavailable_reasons"]["recovery"]
        assert manifest["system_measurements"]["evidence_class"] == "DEVELOPMENT_ONLY"
        assert manifest["system_measurements"]["input_provenance"]["status"] == "descriptor_and_CSV_integrity_only"
        bundle = (root/manifest["request_log"]).parent
        assert not list(bundle.parent.glob(".*"))
        for filename, checksum in read_json(bundle/"integrity.json").items():
            assert sha256_file(bundle/filename) == checksum
        snapshots = read_json(bundle/"snapshots.json")
        assert len(snapshots) == 5 and snapshots["initial"]["requests"] == 0
        assert snapshots["after_post"]["requests"] == 60000
        metrics = read_json(bundle/"metrics.json")["scientific"]
        assert metrics["totals"]["measured"]["request_count"] == 50000
        assert metrics["totals"]["all"]["request_count"] == 60000
        observations = read_json(bundle/"windows.json")
        assert len(observations["windows"]) == 30 and all(x["complete"] for x in observations["windows"])
        assert observations["windows"][0]["start_offset"] == 0
        assert observations["windows"][-1]["end_offset_exclusive"] == 30000
        logs = read_log(bundle/"requests.jsonl.gz")
        events = read_log(bundle/"events.jsonl.gz")
        assert len(logs) == len(events) == 60000
        for seq in (0, 9999, 10000, 19999, 20000, 29999, 30000, 59999):
            validate_record("request", logs[seq])
            assert logs[seq]["seq"] == seq
        for phase in sim.PHASES:
            summary = manifest["phase_summaries"][phase]
            rows = [r for r in logs if r["phase"] == phase]
            assert summary["hits"] == sum(r["hit"] for r in rows)
            assert summary["misses"] == len(rows)-summary["hits"]
            assert summary["db_select_attempts"] is None
            assert summary["peak_rss_bytes"] > 0 and summary["cpu_s"] >= 0
    for filename in ("requests.jsonl.gz", "events.jsonl.gz", "metrics.json", "windows.json", "snapshots.json", "integrity.json"):
        x = (tmp_path/"a"/a["request_log"]).parent/filename
        y = (tmp_path/"b"/b["request_log"]).parent/filename
        assert x.read_bytes() == y.read_bytes()
    with pytest.raises(FileExistsError):
        sim.run(descriptor, path, "lru_twohit", 1, tmp_path/"a")
    assert read_json((tmp_path/"a"/a["request_log"]).parent/"metrics.json")["scientific"] == metrics


@pytest.mark.parametrize("field,bad", [
    ("schema_version", 1), ("contract_version", 1), ("seed", 1), ("seed", True),
    ("budget_bytes", 0), ("budget_bytes", 2200), ("budget_bytes", 20000.0),
    ("ghost_fraction", 0), ("ghost_fraction", .25), ("scenario_id", "../escape"),
    ("phase_lengths", dict(warmup=0, pre=10000, scan=10000, post=30000)),
    ("recovery_window", 999), ("workload_group_id", "cluster017-sim"),
    ("config_sha256", "0"*64), ("workload_sha256", "0"*64),
    ("ghost_reserve_bytes", 1), ("minimum_budget_bytes", 1), ("concurrency", 2),
])
def test_invalid_descriptor_before_policy_or_output(core_input, tmp_path, monkeypatch, field, bad):
    descriptor, path = core_input
    descriptor = copy.deepcopy(descriptor)
    descriptor[field] = bad
    monkeypatch.setattr(sim, "create_policy", lambda *args: pytest.fail("replay started for invalid descriptor"))
    output = tmp_path/"out"
    with pytest.raises((ValueError, ValidationError)):
        sim.run(descriptor, path, "lru_all", 1, output)
    assert not output.exists()


@pytest.mark.parametrize("policy,repeat", [("unknown", 1), ("LRU", 1), (None, 1),
                                          ("lru_all", 0), ("lru_all", 6), ("lru_all", True), ("lru_all", 1.0)])
def test_invalid_policy_repeat(core_input, tmp_path, monkeypatch, policy, repeat):
    descriptor, path = core_input
    monkeypatch.setattr(sim, "create_policy", lambda *args: pytest.fail("invalid replay"))
    with pytest.raises((ValueError, ValidationError)):
        sim.run(descriptor, path, policy, repeat, tmp_path/"out")
    assert not (tmp_path/"out").exists()


@pytest.mark.parametrize("mutation", ["header", "count", "columns", "seq", "phase", "size", "flag", "source", "namespace", "scan_key", "crlf", "utf8", "positions"])
def test_malformed_csv_before_replay(core_input, tmp_path, monkeypatch, mutation):
    descriptor, original = core_input
    descriptor = copy.deepcopy(descriptor)
    data = original.read_bytes()
    lines = data.splitlines(keepends=True)
    if mutation == "header":
        lines[0] = b"invalid\n"
    elif mutation == "count":
        lines.pop()
    elif mutation == "crlf":
        lines[1] = lines[1].replace(b"\n", b"\r\n")
    elif mutation == "utf8":
        lines[1] = b"\xff\n"
    elif mutation == "positions":
        descriptor["replacement_positions_sha256"] = "0"*64
    else:
        if mutation == "scan_key":
            index = next(i for i, line in enumerate(lines) if b",scan:cluster052-sim:20261127:" in line)
            fields = lines[index].decode().strip().split(",")
            fields[2] += "bad"
        else:
            index = 1
            fields = lines[index].decode().strip().split(",")
            changes = {"columns": (0, "0,extra"), "seq": (0, "1"), "phase": (1, "pre"), "size": (3, "1"),
                       "flag": (4, "2"), "source": (5, "1"), "namespace": (2, "a")}
            column, value = changes[mutation]
            fields[column] = value
        lines[index] = (",".join(fields)+"\n").encode()
    path = tmp_path/descriptor["workload_path"]
    path.parent.mkdir(parents=True)
    path.write_bytes(b"".join(lines))
    descriptor["workload_sha256"] = sha256_file(path)
    monkeypatch.setattr(sim, "create_policy", lambda *args: pytest.fail("invalid workload replay"))
    with pytest.raises(ValueError):
        sim.run(descriptor, path, "lru_all", 1, tmp_path/"out")
    assert not (tmp_path/"out").exists()


def test_output_file_and_workload_path_mismatch(core_input, tmp_path):
    descriptor, path = core_input
    target = tmp_path/"file"
    target.write_text("keep", encoding="utf-8")
    with pytest.raises(NotADirectoryError):
        sim.run(descriptor, path, "lru_all", 1, target)
    assert target.read_text() == "keep"
    descriptor = copy.deepcopy(descriptor)
    descriptor["workload_path"] = "workloads/other.csv"
    with pytest.raises(ValueError, match="differs"):
        sim.run(descriptor, path, "lru_all", 1, tmp_path/"out")
    assert not (tmp_path/"out").exists()


@pytest.mark.parametrize("when", ["during_replay", "after_bundle_promotion"])
def test_failed_run_cleanup_preserves_unrelated_files(core_input, tmp_path, monkeypatch, when):
    descriptor, path = core_input
    output = tmp_path/"out"
    parent = output/"raw/sim"/descriptor["scenario_id"]/"lru_all"
    parent.mkdir(parents=True)
    unrelated = parent/"preserve.txt"
    unrelated.write_text("user file", encoding="utf-8")

    def replay(*args, **kwargs):
        folder = args[4]
        (folder/"partial.txt").write_text("incomplete", encoding="utf-8")
        if when == "during_replay":
            raise RuntimeError("injected replay failure")
        # Test publication rollback using a real replay result captured elsewhere.
        return dict(peak_sampled_rss_bytes=1, phase_summaries={}, wall_s=0, measured_wall_s=0)

    monkeypatch.setattr(sim, "_execute_replay", replay)
    if when == "after_bundle_promotion":
        monkeypatch.setattr(sim, "validate_record", lambda *args: None)
        monkeypatch.setattr(sim, "write_json", lambda *args: (_ for _ in ()).throw(RuntimeError("injected publish failure")))
    with pytest.raises(RuntimeError, match="injected"):
        sim.run(descriptor, path, "lru_all", 1, output)
    assert list(parent.iterdir()) == [unrelated]


def test_existing_bundle_or_lock_is_never_overwritten(core_input, tmp_path):
    descriptor, path = core_input
    parent = tmp_path/"raw/sim"/descriptor["scenario_id"]/"lru_all"
    parent.mkdir(parents=True)
    bundle = parent/"run_1"
    bundle.mkdir()
    with pytest.raises(FileExistsError):
        sim.run(descriptor, path, "lru_all", 1, tmp_path)
    bundle.rmdir()
    lock = parent/".run_1.lock"
    lock.write_text("other writer", encoding="utf-8")
    with pytest.raises(FileExistsError):
        sim.run(descriptor, path, "lru_all", 1, tmp_path)
    assert lock.read_text() == "other writer"


@pytest.mark.parametrize("case", ["valid", "payload", "index", "manifest_hash", "control", "missing_companion"])
def test_s2_companion_provenance_validation(tmp_path, case):
    manifest = read_json(ROOT/"data/manifest.json")
    index = read_json(ROOT/"data/scenarios.json")
    descriptor = next(d for d in index["descriptors"] if d["scenario_id"] == "cluster052-sim-c05-s25")
    path = tmp_path/descriptor["workload_path"]
    if case == "payload":
        manifest["workloads"][descriptor["workload_path"]]["payload_bytes"] = 2048
    elif case == "index":
        index["descriptors"] = [d for d in index["descriptors"] if d["scenario_id"] != descriptor["scenario_id"]]
    elif case == "manifest_hash":
        manifest["config_sha256"] = "0"*64
    elif case == "control":
        control = next(d for d in index["descriptors"] if d["scenario_id"] == "cluster052-sim-c05-s00")
        control["budget_bytes"] += 1
    (tmp_path/"manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    if case != "missing_companion":
        (tmp_path/"scenarios.json").write_text(json.dumps(index), encoding="utf-8")
    if case == "valid":
        provenance, control = sim._input_provenance(descriptor, path)
        assert provenance["status"] == "linked_S2_manifest_and_index"
        assert control["scenario_id"] == "cluster052-sim-c05-s00"
        assert control["workload_sha256"] == next(d["workload_sha256"] for d in index["descriptors"] if d["scenario_id"] == control["scenario_id"])
    else:
        with pytest.raises((ValueError, FileNotFoundError)):
            sim._input_provenance(descriptor, path)


def test_valid_db_descriptor_is_not_a_simulation():
    descriptor = next(d for d in read_json(ROOT/"data/scenarios.json")["descriptors"] if d["layer"] == "db")
    with pytest.raises(ValueError, match="SIM"):
        sim._validate_scenario(descriptor, "lru_all", 1)
