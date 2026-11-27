"""Fixed-seed differential checks against an independent timestamp/min oracle."""
from dataclasses import astuple
import random

import pytest

from cachepol.policies import create_policy
from tests.policy_checks import assert_invariants, assert_metadata_bounded
from tests.reference_policy import ReferencePolicy

SEEDS = tuple(range(10))
OPERATIONS = 1000
BUDGETS = ((96, 0.10), (220, 0.10), (512, 0.10), (2200, 0.10), (4096, 0.25))


@pytest.mark.parametrize("name", ("lru_all", "lru_twohit", "lfu_all"))
@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("budget,fraction", BUDGETS)
def test_randomized_differential(name, seed, budget, fraction, record_property):
    rng = random.Random(seed)
    policy, oracle = create_policy(name, budget, fraction), ReferencePolicy(name, budget, fraction)
    keys = ["", "ế🙂", "a", "long"*20, "日本語", "🙂"*25]+[f"key{i}" for i in range(24)]
    sizes = (0, 1, 7, 32, 128, 512, 1024, 4096)
    payloads = {key: bytes([i % 256])*rng.choice(sizes) for i, key in enumerate(keys)}
    lookups = completions = 0
    for i in range(OPERATIONS):
        if rng.random() < 0.2:
            key, value = f"scan:{seed}:{i}", bytes(rng.choice(sizes))
        else:
            key = rng.choice(keys)
            value = payloads[key]
        actual, expected = policy.lookup(key), oracle.lookup(key)
        lookups += 1
        assert astuple(actual) == expected, (name, seed, budget, i, key)
        assert policy.snapshot() == oracle.snapshot()
        if not actual.hit:
            duplicate = rng.random() < 0.12
            error = rng.random() < 0.07
            if duplicate:
                assert astuple(policy.lookup(key)) == oracle.lookup(key) == (False, None)
                lookups += 1
            if not error:
                for _ in range(2 if duplicate else 1):
                    assert astuple(policy.complete_miss(key, value)) == oracle.complete_miss(key, value)
                    completions += 1
                    assert policy.snapshot() == oracle.snapshot(), (name, seed, budget, i, key)
        assert assert_invariants(policy, name, budget, fraction) == oracle.snapshot()
        assert_metadata_bounded(policy)
    record_property("policy", name)
    record_property("seed", seed)
    record_property("budget_bytes", budget)
    record_property("ghost_fraction", fraction)
    record_property("generated_operations", OPERATIONS)
    record_property("lookup_calls", lookups)
    record_property("completion_calls", completions)
