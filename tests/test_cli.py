from collections import Counter
import copy
import gzip
import json
from pathlib import Path
import random

import pytest

from cachepol.evidence import inventory
from cachepol.execution import environment, context
from cachepol.storage import canonical_json, write_json
from measure.cli import main
from measure.planning import expand
from measure import runner
from tests.simulator_support import ROOT, read_json

CONFIG = read_json(ROOT/"measure/scenarios.json")
DESCRIPTORS = read_json(ROOT/"data/scenarios.json")["descriptors"]


def test_exact_core_coverage_five_repeats_and_adjacent_pairs():
    plan = expand(CONFIG, DESCRIPTORS)
    assert plan["counts"] == dict(sim=360, db=20)
    assert plan["total_runs"] == 380 and plan["total_requests"] == 21840000
    assert len({r["run_id"] for r in plan["runs"]}) == 380
    counts = Counter((r["scenario_id"], r["policy"]) for r in plan["runs"])
    assert set(counts.values()) == {5}
    for row in plan["runs"]:
        if row["policy"] == "lru_all":
            pair = [r for r in plan["runs"] if r["paired_block"] == row["paired_block"] and r["policy"] == "lru_twohit"][0]
            assert abs(pair["order"]-row["order"]) == 1
            assert pair["workload_sha256"] == row["workload_sha256"] and pair["budget_bytes"] == row["budget_bytes"]
    assert not any(r["layer"] == "db" and r["policy"] == "lfu_all" for r in plan["runs"])


def test_schedule_deterministic_index_order_independent_and_local_rng():
    before = random.getstate()
    a = expand(CONFIG, DESCRIPTORS)
    b = expand(CONFIG, list(reversed(DESCRIPTORS)))
    assert a == b and before == random.getstate()
    orders = {tuple(r["policy"] for r in a["runs"] if r["paired_block"] == block) for block in {r["paired_block"] for r in a["runs"]}}
    assert ("lru_all", "lru_twohit") in orders and ("lru_twohit", "lru_all") in orders


@pytest.mark.parametrize("profile,count", [("sim-only", 360), ("development", 2), ("pilot", 7)])
def test_explicit_profiles_keep_frozen_lengths(profile, count):
    plan = expand(CONFIG, DESCRIPTORS, profile)
    assert plan["total_runs"] == count
    assert all(r["request_count"] == (60000 if r["layer"] == "sim" else 12000) for r in plan["runs"])


@pytest.mark.parametrize("kind", ["omitted", "duplicate", "checksum", "budget", "policy", "repeats"])
def test_bad_index_never_becomes_silent_reduced_matrix(kind):
    ds = copy.deepcopy(DESCRIPTORS)
    if kind == "omitted": ds.pop()
    if kind == "duplicate": ds.append(copy.deepcopy(ds[0]))
    if kind == "checksum": ds[0]["config_sha256"] = "0"*64
    if kind == "budget": ds[0]["budget_bytes"] += 1
    if kind == "policy": ds[0]["policies"] = ["lru_all"]
    if kind == "repeats": ds[0]["repeats"] = 1
    with pytest.raises(Exception): expand(CONFIG, ds)


def test_dry_run_no_prepare_replay_docker_or_output(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runner, "prepare_inputs", lambda *a, **k: pytest.fail("dry run prepared inputs"))
    monkeypatch.setattr(runner, "postgres_up", lambda *a, **k: pytest.fail("dry run started Docker"))
    monkeypatch.setattr(runner, "execute", lambda *a, **k: pytest.fail("dry run executed"))
    output = tmp_path/"must-not-exist"
    assert main(["reproduce", "--profile", "core", "--dry-run", "--output", str(output)]) == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["total_runs"] == 380 and not output.exists()


@pytest.mark.parametrize("command", ["aggregate", "verify", "plots"])
def test_s6_commands_explicitly_nonzero(command, capsys):
    assert main([command, "--results", "results"]) != 0
    assert "Execution failed" in capsys.readouterr().err


def test_invalid_profile_rejected():
    with pytest.raises(SystemExit) as caught: main(["reproduce", "--profile", "reduced-core", "--dry-run"])
    assert caught.value.code == 2
    with pytest.raises(ValueError): expand(CONFIG, DESCRIPTORS, "reduced-core")


def test_fixture_only_sim_smoke_and_no_overwrite(tmp_path, capsys):
    root = tmp_path/"smoke"
    assert main(["smoke", "--sim-only", "--output", str(root)]) == 0
    result = read_json(root/"smoke.json")
    assert result["fixture_only"] and len(result["cases"]) == 6
    assert [c["simulated_misses"] for c in result["cases"]] == [6, 6, 5, 2, 8, 2]
    assert not list(root.rglob("run_1.json"))
    assert main(["smoke", "--sim-only", "--output", str(root)]) == 1


@pytest.mark.parametrize("error,status", [(RuntimeError, "failed"), (KeyboardInterrupt, "interrupted")])
def test_execution_preserves_incomplete_matrix_status(tmp_path, monkeypatch, error, status):
    from cachepol import simulator
    monkeypatch.setattr(runner, "prepare_inputs", lambda *a, **k: DESCRIPTORS)
    monkeypatch.setattr(simulator, "run", lambda *a, **k: (_ for _ in ()).throw(error()))
    root = tmp_path/"execution"
    with pytest.raises(error): runner.execute(ROOT/"data", root, "development", offline=True)
    manifest = read_json(root/"manifests/experiment.json")
    failed = read_json(root/"manifests/execution.failed.json")
    assert manifest["plan"]["total_runs"] == 2
    assert failed["status"] == status and failed["executed_runs"] == 0 and not failed["complete"]
    assert not (root/"manifests/execution.json").exists()
    with pytest.raises(FileExistsError): runner.execute(ROOT/"data", root, "development")


def test_official_rejects_dirty_candidate_without_output(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "prepare_inputs", lambda *a, **k: DESCRIPTORS)
    env = environment()
    env["code_worktree_dirty"] = True
    monkeypatch.setattr(runner, "environment", lambda: env)
    with pytest.raises(ValueError, match="clean"):
        runner.execute(ROOT/"data", tmp_path/"official", "core", purpose="official")
    assert not (tmp_path/"official").exists()


def test_compression_levels_preserve_logical_hash_and_invalid_format_rejects(tmp_path):
    raw = b'{"latency_ms":1.234567890123456,"seq":0}\n'*100
    a, b = tmp_path/"a.jsonl.gz", tmp_path/"b.jsonl.gz"
    a.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0))
    b.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    assert inventory(a)["logical_sha256"] == inventory(b)["logical_sha256"]
    assert inventory(a)["stored_sha256"] != inventory(b)["stored_sha256"]
    a.write_bytes(b"not a gzip file")
    with pytest.raises(OSError): inventory(a)


def test_experiment_context_rejects_missing_plan_identity(tmp_path):
    write_json(tmp_path/"manifests/experiment.json", dict(experiment_schema_version=1, purpose="development",
               plan=dict(runs=[]), plan_sha256="0"*64))
    with pytest.raises(ValueError, match="integrity"): context(tmp_path, "unknown")


def test_failed_delegate_status_never_completes_matrix(tmp_path, monkeypatch):
    from cachepol import simulator, driver
    from cachepol.evidence import seal
    monkeypatch.setattr(runner, "prepare_inputs", lambda *a, **k: DESCRIPTORS)
    monkeypatch.setattr(runner, "postgres_up", lambda: None)
    def failed_delegate(scenario, workload_path, policy, repeat, output):
        # Isolated orchestration double: no real measurements or HTTP/DB backend.
        path = output/f"raw/{scenario['layer']}/{scenario['scenario_id']}/{policy}/run_{repeat}.json"
        value = dict(status="failed", phase_summaries=dict(pre=dict(request_count=1, misses=1)), measured_wall_s=1)
        write_json(path, value)
        bundle = path.with_suffix("")
        write_json(bundle/"unit_double.json", dict(unit_only=True))
        seal(bundle)
        return value
    monkeypatch.setattr(simulator, "run", failed_delegate)
    monkeypatch.setattr(driver, "run", failed_delegate)
    root = tmp_path/"failed-status"
    with pytest.raises(RuntimeError, match="reported failed"):
        runner.execute(ROOT/"data", root, "development", offline=True)
    assert not (root/"manifests/execution.json").exists()
    failed = read_json(root/"manifests/execution.failed.json")
    assert failed["status"] == "failed" and failed["executed_runs"] == 0
