import csv
from collections import OrderedDict
from dataclasses import FrozenInstanceError, astuple
import hashlib
import json
from pathlib import Path

import pytest

from cachepol.policies import InsertResult, Lookup, create_policy
from tests.policy_checks import assert_invariants, assert_metadata_bounded
from tests.reference_policy import ReferencePolicy

NAMES = ("lru_all", "lru_twohit", "lfu_all")
FIXTURES = Path(__file__).parent / "fixtures"


def read(name):
    return json.loads((FIXTURES/name).read_text(encoding="utf-8"))


def request(policy, key, value=b"x"):
    result = policy.lookup(key)
    return result, None if result.hit else policy.complete_miss(key, value)


def admit(policy, name, key, value=b"x"):
    lookup, result = request(policy, key, value)
    assert not lookup.hit
    if name == "lru_twohit":
        assert not result.admitted
        lookup, result = request(policy, key, value)
        assert not lookup.hit
    assert result.admitted
    return result


@pytest.mark.parametrize("name", NAMES)
def test_empty_snapshot(name):
    policy = create_policy(name, 500)
    state = assert_invariants(policy, name, 500)
    assert state["resident_keys"] == state["ghost_keys"] == []
    assert state["requests"] == state["completed_misses"] == state["peak_logical_bytes"] == 0
    assert_metadata_bounded(policy)


def test_return_records_are_immutable():
    lookup, inserted = Lookup(False, None), InsertResult(True, 2, 132)
    assert astuple(lookup) == (False, None)
    assert astuple(inserted) == (True, 2, 132)
    with pytest.raises(FrozenInstanceError):
        lookup.hit = True
    with pytest.raises(FrozenInstanceError):
        inserted.evictions = 0


@pytest.mark.parametrize("name", NAMES)
def test_repeated_key_and_twohit_second_request_still_misses(name):
    policy = create_policy(name, 1000)
    hits = [request(policy, "a")[0].hit for _ in range(6)]
    assert hits == ([False, False, True, True, True, True] if name == "lru_twohit"
                    else [False, True, True, True, True, True])
    state = assert_invariants(policy, name, 1000)
    assert state["admissions"] == 1
    assert state["admission_rejects"] == (1 if name == "lru_twohit" else 0)


@pytest.mark.parametrize("name", ("lru_all", "lru_twohit"))
def test_original_fixture_full_vector_phases_and_memory(name):
    fixture, expected = read("fixture.json"), read("expected.json")["expected"][name]
    policy, oracle = create_policy(name, 2500), ReferencePolicy(name, 2500)
    rows = list(csv.DictReader((FIXTURES/"workload.csv").open(encoding="utf-8", newline="")))
    hits = []
    phases = {phase: dict(requests=0, hits=0, misses=0) for phase in expected["phases"]}
    for row in rows:
        key, value = row["key"], bytes(int(row["size_bytes"]))
        actual, reference = policy.lookup(key), oracle.lookup(key)
        assert astuple(actual) == reference
        assert policy.snapshot() == oracle.snapshot()
        hits.append(actual.hit)
        phase = phases[row["phase"]]
        phase["requests"] += 1
        phase["hits" if actual.hit else "misses"] += 1
        if not actual.hit:
            assert astuple(policy.complete_miss(key, value)) == oracle.complete_miss(key, value)
        assert assert_invariants(policy, name, 2500) == oracle.snapshot()
        assert_metadata_bounded(policy)
    assert hits == fixture["expected"][name]["hit_sequence"]
    assert phases == expected["phases"]
    assert policy.snapshot()["misses"] == 6
    assert sum(row["misses"] for phase, row in phases.items() if phase != "warmup") == expected["measured_selects"]
    assert list(policy._resident) == fixture["expected"][name]["resident_keys_order_lru_to_mru"]
    assert policy.snapshot()["evictions"] == fixture["expected"][name]["resident_evictions"]


@pytest.mark.parametrize("name", ("lru_all", "lru_twohit"))
def test_aabbaabb_counterexample_without_generator_minimum(name):
    fixture = read("counterexample.json")
    policy, oracle = create_policy(name, 2200), ReferencePolicy(name, 2200)
    for key in fixture["keys"]:
        actual, expected = policy.lookup(key), oracle.lookup(key)
        assert astuple(actual) == expected
        if not actual.hit:
            assert astuple(policy.complete_miss(key, bytes(1024))) == oracle.complete_miss(key, bytes(1024))
        assert assert_invariants(policy, name, 2200) == oracle.snapshot()
    state = policy.snapshot()
    for metric, value in fixture["expected"][name].items():
        assert state[metric] == value
    assert state["admissions"] == (2 if name == "lru_all" else 4)
    assert state["admission_rejects"] == (0 if name == "lru_all" else 4)


def test_fixture_bytes_match_inventory():
    for name, digest in read("SHA256.json").items():
        assert hashlib.sha256((FIXTURES/name).read_bytes()).hexdigest() == digest


@pytest.mark.parametrize("name", NAMES)
def test_uncompleted_misses_model_origin_errors_without_rejection_or_history(name):
    policy = create_policy(name, 500)
    for i in range(1000):
        assert policy.lookup(str(i)) == Lookup(False, None)
    state = assert_invariants(policy, name, 500)
    assert state["requests"] == state["misses"] == 1000
    assert state["completed_misses"] == state["admission_rejects"] == 0
    assert not policy._resident and not policy._ghost and policy._first_bucket is None


@pytest.mark.parametrize("name", NAMES)
def test_duplicate_completion_does_not_replace_or_admit_or_evict(name):
    policy = create_policy(name, 500)
    if name == "lru_twohit":
        request(policy, "a", b"original")
    assert not policy.lookup("a").hit
    assert not policy.lookup("a").hit
    assert policy.complete_miss("a", b"original").admitted
    before = policy.snapshot()
    assert policy.complete_miss("a", bytes(10000)) == InsertResult(True, 0, 0)
    after = policy.snapshot()
    assert after == {**before, "completed_misses": before["completed_misses"]+1,
                     "duplicate_completions": before["duplicate_completions"]+1}
    assert policy.lookup("a") == Lookup(True, b"original")


def test_lfu_duplicate_touch_tie_then_frequency_is_unchanged():
    policy = create_policy("lfu_all", 132)
    assert not policy.lookup("a").hit
    assert not policy.lookup("a").hit
    policy.complete_miss("a", b"x")
    request(policy, "b")
    policy.complete_miss("a", b"x")  # outstanding second miss, recency only
    request(policy, "c")
    assert policy.snapshot()["resident_keys"] == ["a", "c"]  # b is oldest at f=1
    request(policy, "d")
    assert policy.snapshot()["resident_keys"] == ["c", "d"]  # a is still f=1
    assert policy.snapshot()["admissions"] == 4
    assert_metadata_bounded(policy)


def test_ghost_eviction_prevents_second_access_admission():
    policy = create_policy("lru_twohit", 400)
    for key in ("a", "b", "a"):
        lookup, completion = request(policy, key)
        assert not lookup.hit and not completion.admitted
    state = assert_invariants(policy, "lru_twohit", 400)
    assert state["ghost_keys"] == ["a"] and state["resident_keys"] == []
    assert state["ghost_evictions"] == 2 and state["ghost_evicted_bytes"] == 66
    assert state["admission_rejects_first_touch"] == 3


def test_ghost_removal_on_admission_is_not_eviction():
    policy = create_policy("lru_twohit", 1000)
    admit(policy, "lru_twohit", "a")
    state = assert_invariants(policy, "lru_twohit", 1000)
    assert state["ghost_keys"] == [] and state["ghost_bytes"] == 0
    assert state["ghost_evictions"] == state["ghost_evicted_bytes"] == 0


def test_resident_eviction_does_not_create_ghost_marker():
    policy = create_policy("lru_twohit", 2200)
    admit(policy, "lru_twohit", "a", bytes(1024))
    admit(policy, "lru_twohit", "b", bytes(1024))
    state = policy.snapshot()
    assert state["resident_keys"] == ["b"] and state["ghost_keys"] == []
    assert request(policy, "a", bytes(1024))[1] == InsertResult(False, 0, 0)
    assert policy.snapshot()["resident_keys"] == ["b"]


def test_oversized_ghost_and_zero_reserve_are_distinct_from_resident_size():
    for budget in (100, 80):
        policy = create_policy("lru_twohit", budget)
        assert request(policy, "a")[1] == InsertResult(False, 0, 0)
        state = assert_invariants(policy, "lru_twohit", budget)
        assert state["admission_rejects_oversized_ghost"] == 1
        assert state["admission_rejects_oversized_resident"] == 0
        assert state["ghost_keys"] == state["resident_keys"] == []
    policy = create_policy("lru_twohit", 80, 0.001)  # floor reserve = 0
    assert request(policy, "a")[1] == InsertResult(False, 0, 0)
    assert policy.snapshot()["admission_rejects_oversized_ghost"] == 1


@pytest.mark.parametrize("name", NAMES)
def test_oversized_resident_does_not_destroy_existing_cache(name):
    policy = create_policy(name, 500)
    admit(policy, name, "hot")
    before = policy.snapshot()
    assert request(policy, "huge", bytes(500))[1] == InsertResult(False, 0, 0)
    after = assert_invariants(policy, name, 500)
    assert after["resident_keys"] == before["resident_keys"]
    assert after["resident_bytes"] == before["resident_bytes"]
    assert after["ghost_keys"] == before["ghost_keys"]
    assert after["evictions"] == before["evictions"]
    assert after["admission_rejects_oversized_resident"] == 1


@pytest.mark.parametrize("name", NAMES)
def test_exact_resident_capacity_and_one_byte_too_large(name):
    policy = create_policy(name, 330)
    limit = 297 if name == "lru_twohit" else 330
    admit(policy, name, "a", bytes(limit-65))
    assert policy.snapshot()["resident_bytes"] == limit
    assert policy.lookup("a").hit
    assert request(policy, "b", bytes(limit-64))[1] == InsertResult(False, 0, 0)
    assert policy.snapshot()["resident_keys"] == ["a"]
    assert policy.snapshot()["unused_ghost_reserve_bytes"] == (33 if name == "lru_twohit" else 0)


@pytest.mark.parametrize("name", NAMES)
def test_multiple_evictions_and_full_logical_evicted_bytes(name):
    policy = create_policy(name, 330)
    for key in ("a", "b", "c"):
        admit(policy, name, key)
    result = admit(policy, name, "d", bytes(230))
    assert result == InsertResult(True, 3, 198)
    state = assert_invariants(policy, name, 330)
    assert state["resident_keys"] == ["d"] and state["resident_bytes"] == 295
    assert state["evictions"] == 3 and state["evicted_bytes"] == 198
    assert_metadata_bounded(policy)


@pytest.mark.parametrize("name", NAMES)
def test_unicode_uses_utf8_bytes_and_payloads_remain_exact(name):
    policy = create_policy(name, 400)
    key, value = "ế🙂", b"0123456789"
    first, result = request(policy, key, value)
    assert not first.hit and len(key.encode("utf-8")) == 7
    if name == "lru_twohit":
        assert not result.admitted and policy.snapshot()["ghost_bytes"] == 39
        request(policy, key, value)
    assert policy.snapshot()["resident_bytes"] == 81
    assert policy.lookup(key) == Lookup(True, value)
    assert_invariants(policy, name, 400)


@pytest.mark.parametrize("name", NAMES)
def test_empty_key_empty_and_variable_payloads(name):
    policy = create_policy(name, 1000)
    for key, value in (("", b""), ("a", b"a"), ("b", bytes(123))):
        admit(policy, name, key, value)
        assert policy.lookup(key) == Lookup(True, value)
    assert policy.snapshot()["resident_bytes"] == 64+66+188
    assert_invariants(policy, name, 1000)


def test_lru_hit_changes_victim():
    policy = create_policy("lru_all", 132)
    request(policy, "a")
    request(policy, "b")
    assert policy.lookup("a").hit
    request(policy, "c")
    assert policy.snapshot()["resident_keys"] == ["a", "c"]


def test_lfu_least_frequency_then_oldest_access_and_reinsert_reset():
    policy = create_policy("lfu_all", 132)
    request(policy, "a")
    request(policy, "b")
    assert policy.lookup("a").hit  # a=2, b=1
    request(policy, "c")  # evict b regardless of a age
    assert policy.snapshot()["resident_keys"] == ["a", "c"]
    assert policy.lookup("c").hit  # a=2 older than c=2
    request(policy, "b")  # evict a, reinsert b=1 (not its prior frequency)
    assert policy.snapshot()["resident_keys"] == ["b", "c"]
    request(policy, "d")
    assert policy.snapshot()["resident_keys"] == ["c", "d"]
    assert_metadata_bounded(policy)


def test_lfu_evicted_high_frequency_is_forgotten_on_reinsert():
    policy = create_policy("lfu_all", 132)
    request(policy, "a")
    request(policy, "b")
    for _ in range(10):
        assert policy.lookup("a").hit
    for _ in range(11):
        assert policy.lookup("b").hit
    request(policy, "c")  # evicts a at f=11; b remains at f=12
    assert "a" not in policy._resident
    request(policy, "a")  # evicts c, reinserted a must start at f=1
    assert policy._resident["a"].bucket.frequency == 1
    assert_metadata_bounded(policy)


@pytest.mark.parametrize("name", NAMES)
def test_snapshot_detached_deterministic_and_behaviorally_pure(name):
    policy, control = create_policy(name, 500), create_policy(name, 500)
    for key in ("b", "a", "b", "a", "c", "c"):
        request(policy, key)
        request(control, key)
    before = control.snapshot()
    for _ in range(20):
        assert policy.snapshot() == before
    detached = policy.snapshot()
    detached["resident_keys"].append("invented")
    detached["ghost_keys"].clear()
    detached["requests"] = -100
    assert policy.snapshot() == before
    for key in ("a", "d", "d", "e", "e", "f", "f", "g", "g"):
        assert request(policy, key, bytes(90)) == request(control, key, bytes(90))
        assert policy.snapshot() == control.snapshot()
    assert_invariants(policy, name, 500)


@pytest.mark.parametrize("name", NAMES)
def test_instances_are_independent(name):
    first, second = create_policy(name, 500), create_policy(name, 500)
    admit(first, name, "a")
    assert second.snapshot()["requests"] == second.snapshot()["resident_bytes"] == 0
    assert second.lookup("a") == Lookup(False, None)


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("budget", [True, False, None, 1.0, "500", 0, -1])
def test_invalid_budgets(name, budget):
    with pytest.raises((TypeError, ValueError)):
        create_policy(name, budget)


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("fraction", [True, False, None, "0.1", 0, 1, -0.1,
                                     float("inf"), float("-inf"), float("nan"), 10**400])
def test_invalid_ghost_fraction_even_for_admit_all(name, fraction):
    with pytest.raises((TypeError, ValueError)):
        create_policy(name, 500, fraction)


@pytest.mark.parametrize("name", [None, True, "", "LRU", "no_cache", []])
def test_invalid_policy_name(name):
    with pytest.raises(ValueError):
        create_policy(name, 500)


def test_fraction_floor_uses_exact_declared_decimal_for_huge_budget():
    budget = 10**30+9
    policy = create_policy("lru_twohit", budget)
    assert policy.snapshot()["unused_ghost_reserve_bytes"] == budget//10


@pytest.mark.parametrize("name", NAMES)
def test_invalid_operation_arguments_do_not_mutate_state(name):
    policy = create_policy(name, 500)
    before = policy.snapshot()
    for operation in (lambda: policy.lookup(None), lambda: policy.complete_miss(None, b"a"),
                      lambda: policy.complete_miss("a", bytearray(b"a"))):
        with pytest.raises(TypeError):
            operation()
        assert policy.snapshot() == before


class NoScan(OrderedDict):
    def __iter__(self):
        raise AssertionError("hot path iterated the whole mapping")

    def items(self):
        raise AssertionError("hot path scanned items")

    def values(self):
        raise AssertionError("hot path scanned values")

    def keys(self):
        raise AssertionError("hot path scanned keys")


@pytest.mark.parametrize("name", NAMES)
def test_hot_path_does_not_scan_resident_or_ghost_mapping(name):
    policy = create_policy(name, 4096)
    policy._resident = NoScan(policy._resident)
    policy._ghost = NoScan(policy._ghost)
    for i in range(2000):
        request(policy, f"k{i % 37}", bytes(i % 123))
    # Deliberately bypass the scan guards only to restore a normal snapshot.
    policy._resident = OrderedDict(OrderedDict.items(policy._resident))
    policy._ghost = OrderedDict(OrderedDict.items(policy._ghost))
    assert_invariants(policy, name, 4096)
    assert_metadata_bounded(policy)
