"""Tests-only tiny fixture adapter and independently computed replay expectations."""
import csv
import gzip
import hashlib
import json
from pathlib import Path

from cachepol import simulator as sim
from tests.reference_policy import ReferencePolicy

ROOT = Path(__file__).resolve().parents[1]
POLICIES = ("lru_all", "lru_twohit", "lfu_all")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_log(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def fixture(tmp, phases, budget=2500, sizes=None, window=2, policy="lru_all"):
    """Does not fabricate a core descriptor or a frozen root run record."""
    tmp.mkdir(parents=True, exist_ok=True)
    path = tmp/"fixture.csv"
    sizes = sizes or {}
    rows = []
    for phase in sim.PHASES:
        for key in phases[phase]:
            i = len(rows)
            rows.append(dict(seq=i, phase=phase, key=key, size_bytes=sizes.get(key, 1024), is_scan=0, source_seq=i))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=sim.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    scenario = dict(scenario_id="test-fixture", phase_lengths={p: len(phases[p]) for p in sim.PHASES},
                    budget_bytes=budget, ghost_fraction=.1, recovery_window=window,
                    workload_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    requests = sim._read_requests(path, scenario, fixture=True)
    folder = tmp/"raw"
    result = sim._execute_replay(scenario, requests, policy, 1, folder, fixture_only=True)
    return scenario, requests, folder, result


class ObservedReference(ReferencePolicy):
    def observe(self):
        super().observe()
        self.mutations.append([self.resident_bytes(), self.ghost_bytes()])


def cross_check(scenario, requests, folder, result, name):
    """Every outcome, mutation, scalar, phase delta and boundary vs slow oracle."""
    oracle = ObservedReference(name, scenario["budget_bytes"], scenario["ghost_fraction"])
    logs, events = read_log(folder/"requests.jsonl.gz"), read_log(folder/"events.jsonl.gz")
    snapshots = read_json(folder/"snapshots.json")
    assert snapshots["initial"] == oracle.snapshot()
    cursor = 0
    for phase in sim.PHASES:
        opening = oracle.snapshot()
        peak = opening["resident_bytes"]+opening["ghost_bytes"]
        requested_bytes = hit_bytes = 0
        for _ in range(scenario["phase_lengths"][phase]):
            row = requests[cursor]
            oracle.mutations = []
            before = oracle.resident_bytes()+oracle.ghost_bytes()
            hit, value = oracle.lookup(row.key)
            if not hit:
                digest = hashlib.sha256(row.key.encode("utf-8")).digest()
                value = (digest*((row.size_bytes+31)//32))[:row.size_bytes]
                oracle.complete_miss(row.key, value)
            expected = oracle.snapshot()
            assert logs[cursor]["hit"] == hit
            assert events[cursor]["payload_sha256"] == hashlib.sha256(value).hexdigest()
            assert events[cursor]["scalars"] == {k: v for k, v in expected.items() if not k.endswith("_keys")}
            assert events[cursor]["memory_mutations"] == oracle.mutations
            request_peak = max([before]+[sum(parts) for parts in oracle.mutations])
            assert events[cursor]["request_peak_logical_bytes"] == request_peak
            peak = max(peak, request_peak)
            requested_bytes += row.size_bytes
            hit_bytes += row.size_bytes*hit
            cursor += 1
        summary = result["phase_summaries"][phase]
        end = oracle.snapshot()
        assert snapshots["after_"+phase] == end
        assert summary["request_count"] == end["requests"]-opening["requests"]
        for key in ("hits", "misses", "admissions", "evicted_bytes", "ghost_evictions", "ghost_evicted_bytes"):
            assert summary[key] == end[key]-opening[key]
        for target, source in (("rejects", "admission_rejects"), ("resident_evictions", "evictions")):
            assert summary[target] == end[source]-opening[source]
        assert summary["peak_logical_bytes"] == peak
        assert summary["requested_bytes"] == requested_bytes and summary["hit_bytes"] == hit_bytes
        assert summary["modeled_backend_reads"] == summary["misses"]
    totals = result["scientific"]["totals"]
    assert totals["all"]["request_count"] == len(requests)
    assert totals["all"]["misses"] == oracle.counts["misses"]
    assert totals["measured"]["misses"] == sum(result["phase_summaries"][p]["misses"] for p in ("pre", "scan", "post"))
    return oracle
