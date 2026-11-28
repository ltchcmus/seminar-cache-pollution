import ast
import hashlib
import json
import random

import pytest

from cachepol import simulator as sim
from cachepol.contracts import validate_record
from cachepol.policies import create_policy
from tests.simulator_support import POLICIES, ROOT, cross_check, fixture, read_json, read_log


@pytest.mark.parametrize("name", POLICIES)
def test_original_shared_fixture(name, tmp_path):
    path = ROOT/"tests/fixtures/workload.csv"
    scenario = dict(scenario_id="original-fixture", phase_lengths=dict(warmup=2, pre=2, scan=2, post=4),
                    budget_bytes=2500, ghost_fraction=.1, recovery_window=2,
                    workload_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    requests = sim._read_requests(path, scenario, fixture=True)
    result = sim._execute_replay(scenario, requests, name, 1, tmp_path, fixture_only=True)
    oracle = cross_check(scenario, requests, tmp_path, result, name)
    if name != "lfu_all":
        golden = read_json(ROOT/"tests/fixtures/fixture.json")["expected"][name]
        assert [x["hit"] for x in read_log(tmp_path/"requests.jsonl.gz")] == golden["hit_sequence"]
        assert result["scientific"]["totals"]["all"]["misses"] == 6
        assert result["scientific"]["totals"]["measured"]["misses"] == (5 if name == "lru_all" else 4)
    else:
        assert oracle.counts["misses"] == 5  # independent timestamp/frequency oracle, not LRU expectation
        assert result["scientific"]["totals"]["measured"]["misses"] == 4
    for record in read_log(tmp_path/"requests.jsonl.gz"):
        validate_record("request", record)
        assert all(record[k] is None and record["unavailable_reasons"][k] for k in sim.NULL_REQUEST)
    for snapshot in read_json(tmp_path/"snapshots.json").values():
        validate_record("snapshot", snapshot)
    assert read_json(tmp_path/"metrics.json")["fixture_only"] is True


@pytest.mark.parametrize("name,misses,hits", [("lru_all", 2, 6), ("lru_twohit", 8, 0), ("lfu_all", 2, 6)])
def test_counterexample_no_minimum_adjustment(name, misses, hits, tmp_path):
    phases = dict(warmup=list("aa"), pre=list("bb"), scan=list("aa"), post=list("bb"))
    scenario, requests, folder, result = fixture(tmp_path, phases, budget=2200, policy=name)
    cross_check(scenario, requests, folder, result, name)
    totals = result["scientific"]["totals"]["all"]
    assert (totals["misses"], totals["hits"]) == (misses, hits)
    assert scenario["budget_bytes"] == 2200


@pytest.mark.parametrize("name", POLICIES)
@pytest.mark.parametrize("budget", [100, 700, 2500])
@pytest.mark.parametrize("seed", range(10))
def test_randomized_independent_every_request_and_mutation(name, budget, seed, tmp_path):
    rng = random.Random(seed)
    keys = ["a", "b", "c", "ế🙂", "long"*12, "z"*100]
    sizes = {key: rng.choice([1, 32, 200, 1024, 3000]) for key in keys}
    phases = {p: [rng.choice(keys) for _ in range(rng.randint(1, 30))] for p in sim.PHASES}
    args = fixture(tmp_path, phases, budget=budget, sizes=sizes, policy=name)
    cross_check(*args, name)


def test_phase_peak_includes_opening_and_can_fall_after_global_peak(tmp_path):
    phases = dict(warmup=["a"], pre=["b"], scan=["b"], post=["b"])
    scenario, requests, folder, result = fixture(tmp_path, phases, budget=1000, sizes={"a": 935, "b": 1})
    cross_check(scenario, requests, folder, result, "lru_all")
    assert [result["phase_summaries"][p]["peak_logical_bytes"] for p in sim.PHASES] == [1000, 1000, 66, 66]
    assert result["scientific"]["overall_peak_logical_bytes"] == 1000
    assert result["scientific"]["totals"]["measured"]["requested_bytes"] == 3
    assert result["scientific"]["totals"]["measured"]["hit_bytes"] == 2
    assert result["scientific"]["totals"]["all"]["evicted_bytes"] == 1000


@pytest.mark.parametrize("name", POLICIES)
def test_reset_determinism_and_only_five_full_snapshots(name, tmp_path, monkeypatch):
    factory = sim.create_policy
    instances, counts = [], []

    def instrumented(*args):
        policy = factory(*args)
        instances.append(policy)
        count = [0]
        counts.append(count)
        original = policy.snapshot

        def snapshot():
            count[0] += 1
            return original()

        policy.snapshot = snapshot
        return policy

    monkeypatch.setattr(sim, "create_policy", instrumented)
    phases = dict(warmup=list("aa"), pre=list("bb"), scan=list("xy"), post=list("ababab"))
    a = fixture(tmp_path/"a", phases, policy=name)
    b = fixture(tmp_path/"b", phases, policy=name)
    assert instances[0] is not instances[1]
    assert counts == [[5], [5]]
    assert all(x._memory_observer is None for x in instances)
    assert a[3]["scientific"] == b[3]["scientific"]
    for filename in ("requests.jsonl.gz", "events.jsonl.gz", "snapshots.json", "windows.json", "metrics.json", "integrity.json"):
        assert (a[2]/filename).read_bytes() == (b[2]/filename).read_bytes()


def test_hot_ties_denominators_and_partial_windows(tmp_path):
    phases = dict(warmup=["x"], pre=["b", "a"], scan=["x"], post=list("ababa"))
    _, _, folder, result = fixture(tmp_path, phases, budget=1200, window=2)
    hot = result["scientific"]["hot_set"]
    assert hot["hot_keys"] == ["a"]
    assert hot["boundaries"]["pre"]["present_denominator"] == 1
    assert hot["boundaries"]["scan"]["retained_fraction"] == 0
    assert hot["boundaries"]["post"]["retained_fraction"] == 1
    windows = read_json(folder/"windows.json")
    assert windows["observation_only"] is True and windows["matched_control"] is None
    assert [(w["start_offset"], w["end_offset_exclusive"], w["complete"]) for w in windows["windows"]] == [(0, 2, True), (2, 4, True), (4, 5, False)]
    for w in windows["windows"]:
        assert w["hits"]+w["misses"] == w["request_count"]
        assert w["hit_rate"] == w["hits"]/w["request_count"]


def test_hot_absent_before_scan_and_zero_division(tmp_path):
    phases = {p: ["a"] for p in sim.PHASES}
    _, _, _, result = fixture(tmp_path, phases, budget=100)
    hot = result["scientific"]["hot_set"]["boundaries"]["scan"]
    assert hot["retention_denominator"] == 0 and hot["retained_fraction"] is None
    assert hot["unavailable_reasons"]["retained_fraction"]
    assert result["scientific"]["totals"]["all"]["hit_rate_pct"] == 0
    empty = sim._rates(0, 0, 0, 0, 0)
    assert all(empty[k] is None for k in ("hit_rate_pct", "byte_hit_rate_pct", "modeled_backend_reads_per_1000"))
    assert len(empty["unavailable_reasons"]) == 3


def test_hot_set_ceil_and_sampled_rss_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr(sim, "_rss", lambda *args: None)
    keys = [f"key{i:03}" for i in range(101)]
    phases = dict(warmup=["x"], pre=list(reversed(keys))+[keys[-1]], scan=["x"], post=["x"])
    _, _, _, result = fixture(tmp_path, phases, sizes={k: 1 for k in keys+["x"]}, budget=20000)
    assert result["scientific"]["hot_set"]["hot_keys"] == [keys[-1], keys[0]]
    assert result["peak_sampled_rss_bytes"] is None
    for phase in sim.PHASES:
        assert result["phase_summaries"][phase]["peak_rss_bytes"] is None
        assert result["phase_summaries"][phase]["unavailable_reasons"]["peak_rss_bytes"]


@pytest.mark.parametrize("length", [0, -1, True])
def test_empty_or_invalid_phase_is_rejected(length, tmp_path):
    scenario = dict(phase_lengths=dict(warmup=length, pre=1, scan=1, post=1))
    with pytest.raises(ValueError, match="positive phase"):
        sim._read_requests(tmp_path/"unused.csv", scenario, fixture=True)


def test_measured_all_hits_keeps_warmup_counters(tmp_path):
    _, _, folder, result = fixture(tmp_path, {p: ["a", "a"] for p in sim.PHASES})
    totals = result["scientific"]["totals"]
    assert totals["measured"]["hits"] == 6 and totals["measured"]["misses"] == 0
    assert totals["measured"]["hit_rate_pct"] == totals["measured"]["byte_hit_rate_pct"] == 100
    assert read_json(folder/"snapshots.json")["after_post"]["requests"] == 8


@pytest.mark.parametrize("budget,key,size,reason", [(100, "a", 1024, "oversized_resident"),
                                                    (300, "a", 1, "oversized_ghost"),
                                                    (1000, "a", 1, "first_touch")])
def test_reject_reasons(budget, key, size, reason, tmp_path):
    phases = {p: [key] for p in sim.PHASES}
    scenario, requests, folder, result = fixture(tmp_path, phases, budget=budget, sizes={key: size}, policy="lru_twohit")
    cross_check(scenario, requests, folder, result, "lru_twohit")
    assert result["phase_summaries"]["warmup"]["admission_rejects_"+reason] == 1


def test_negative_counter_aborts_and_detaches(tmp_path, monkeypatch):
    policy = create_policy("lru_all", 2500)
    original = policy._metrics

    def broken():
        result = original()
        if result["requests"]:
            result["hits"] = -1
        return result

    policy._metrics = broken
    monkeypatch.setattr(sim, "create_policy", lambda *args: policy)
    with pytest.raises(ValueError, match="negative"):
        fixture(tmp_path, {p: ["a"] for p in sim.PHASES})
    assert policy._memory_observer is None


def test_scalar_view_detached_no_key_iteration():
    policy = create_policy("lru_all", 2500)

    class NoIteration(dict):
        def __iter__(self):
            raise AssertionError("scalar view iterated keys")

    policy._resident = policy._ghost = NoIteration()
    state = policy._metrics()
    state["requests"] = 999
    assert policy._metrics()["requests"] == 0
    with pytest.raises(TypeError):
        policy._set_memory_observer(3)


def test_phase_clock_ends_at_completion_before_final_evidence_write(tmp_path, monkeypatch):
    # A controlled clock separates dispatch/completion from JSONL overhead.
    clock = [0]
    factory, serialize = sim.create_policy, sim.canonical_json

    def instrumented(*args):
        policy = factory(*args)
        lookup, complete = policy.lookup, policy.complete_miss

        def timed_lookup(key):
            clock[0] += 40
            return lookup(key)

        def timed_complete(key, value):
            clock[0] += 60
            return complete(key, value)

        policy.lookup, policy.complete_miss = timed_lookup, timed_complete
        return policy

    def slow_evidence(record):
        clock[0] += 1000
        return serialize(record)

    monkeypatch.setattr(sim, "create_policy", instrumented)
    monkeypatch.setattr(sim.time, "perf_counter_ns", lambda: clock[0])
    monkeypatch.setattr(sim, "canonical_json", slow_evidence)
    _, _, _, result = fixture(tmp_path, dict(warmup=["a"], pre=["b"], scan=["c"], post=["d"]))
    for phase in sim.PHASES:
        summary = result["phase_summaries"][phase]
        assert summary["wall_end_ns"]-summary["wall_start_ns"] == 100
        assert summary["duration_s"] == 100/1e9
    assert result["measured_wall_s"] == 300/1e9


def test_simulator_has_no_forbidden_imports():
    tree = ast.parse((ROOT/"src/cachepol/simulator.py").read_text(encoding="utf-8"))
    modules = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    assert not any(m and any(part in m.split(".") for part in ("workload", "trace", "requests", "http", "psycopg")) for m in modules)
