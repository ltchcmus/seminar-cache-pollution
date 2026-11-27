"""Development-only access smoke, not an official research benchmark."""
import time

import pytest

from cachepol.policies import create_policy
from tests.policy_checks import assert_invariants, assert_metadata_bounded


@pytest.mark.parametrize("name", ("lru_all", "lru_twohit", "lfu_all"))
def test_generated_access_smoke(name, record_property):
    budget, accesses = 65536, 100000
    policy = create_policy(name, budget)
    payload = bytes(64)
    max_resident = max_ghost = max_buckets = 0
    started = time.perf_counter_ns()
    for i in range(accesses):
        key = f"hot:{i % 32}" if i % 5 < 2 else f"scan:{i}"
        if not policy.lookup(key).hit:
            policy.complete_miss(key, payload)
        if i % 1000 == 0:
            assert_invariants(policy, name, budget)
            max_buckets = max(max_buckets, assert_metadata_bounded(policy))
            max_resident = max(max_resident, len(policy._resident))
            max_ghost = max(max_ghost, len(policy._ghost))
    elapsed_s = (time.perf_counter_ns()-started)/1e9
    state = assert_invariants(policy, name, budget)
    max_buckets = max(max_buckets, assert_metadata_bounded(policy))
    max_resident = max(max_resident, len(policy._resident))
    max_ghost = max(max_ghost, len(policy._ghost))
    assert state["requests"] == accesses
    assert max_resident <= budget//64 and max_ghost <= (budget//10)//32
    assert max_buckets <= max_resident
    assert state["resident_bytes"]+state["ghost_bytes"] <= budget
    record_property("development_smoke_only", True)
    record_property("policy", name)
    record_property("accesses", accesses)
    record_property("elapsed_s_with_periodic_test_checks", elapsed_s)
    record_property("sampled_max_resident_keys", max_resident)
    record_property("sampled_max_ghost_keys", max_ghost)
    record_property("sampled_max_frequency_buckets", max_buckets)
