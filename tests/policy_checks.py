"""Independent assertions on observable v2 state and bounded internal metadata."""
import json
from decimal import Decimal
from pathlib import Path


SNAPSHOT_FIELDS = set(json.loads((Path(__file__).parents[1] / "docs/schemas/contract.schema.json")
                                .read_text(encoding="utf-8"))["$defs"]["snapshot"]["required"])


def assert_invariants(policy, name, budget, fraction=0.1):
    state = policy.snapshot()
    assert state.keys() == SNAPSHOT_FIELDS
    assert json.loads(json.dumps(state, ensure_ascii=False)) == state
    for key, value in state.items():
        if key.endswith("_keys"):
            assert value == sorted(set(value))
            assert all(isinstance(k, str) for k in value)
        else:
            assert type(value) is int and value >= 0, (key, value)
    reserve = int(Decimal(str(fraction))*budget) if name == "lru_twohit" else 0
    assert state["requests"] == state["hits"]+state["misses"]
    assert state["completed_misses"] == (state["admissions"]+state["admission_rejects"]
                                          + state["duplicate_completions"])
    assert state["admission_rejects"] == sum(state["admission_rejects_"+reason]
                                            for reason in ("first_touch", "oversized_resident", "oversized_ghost"))
    assert not set(state["resident_keys"]).intersection(state["ghost_keys"])
    assert state["resident_bytes"] <= budget-reserve
    assert state["ghost_bytes"] <= reserve
    assert state["unused_ghost_reserve_bytes"] == reserve-state["ghost_bytes"]
    assert state["resident_bytes"]+state["ghost_bytes"] <= state["peak_logical_bytes"] <= budget
    if name != "lru_twohit":
        assert state["ghost_keys"] == []
        assert state["ghost_bytes"] == state["ghost_evictions"] == state["ghost_evicted_bytes"] == 0
    return state


def assert_metadata_bounded(policy):
    resident = policy._resident
    assert policy._resident_bytes == sum(len(e.value)+len(k.encode("utf-8"))+64
                                         for k, e in resident.items())
    assert policy._ghost_bytes == sum(len(k.encode("utf-8"))+32 for k in policy._ghost)
    assert all(cost == len(k.encode("utf-8"))+32 for k, cost in policy._ghost.items())
    keys, bucket_ids = set(), set()
    node, previous, last_frequency = policy._first_bucket, None, 0
    while node is not None:
        assert id(node) not in bucket_ids
        bucket_ids.add(id(node))
        assert node.prev is previous and node.frequency > last_frequency
        assert node.keys
        for key in node.keys:
            assert key not in keys and key in resident
            assert resident[key].bucket is node
            keys.add(key)
        last_frequency = node.frequency
        previous, node = node, node.next
    if policy._lfu:
        assert keys == set(resident) and len(bucket_ids) <= len(resident)
    else:
        assert not bucket_ids and all(e.bucket is None for e in resident.values())
    return len(bucket_ids)
