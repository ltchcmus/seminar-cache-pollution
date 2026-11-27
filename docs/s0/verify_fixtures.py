"""Slow, finite-fixture oracle only. Never imports or implements the production API.

Run from repository root: .venv/Scripts/python.exe docs/s0/verify_fixtures.py
All states use lists and recomputed byte sums; deliberately unsuitable for research.
"""
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "tests" / "fixtures"


def read(name):
    return json.loads((F / name).read_text(encoding="utf-8"))


def oracle(keys, budget, twohit):
    resident, ghost, vector = [], [], []
    evictions = admissions = rejects = peak = 0
    ghost_limit = budget // 10 if twohit else 0
    resident_limit = budget - ghost_limit
    cost = lambda k: 1024 + len(k.encode("utf-8")) + 64
    gcost = lambda k: len(k.encode("utf-8")) + 32
    for key in keys:
        hit = key in resident
        vector.append(hit)
        if hit:
            resident.remove(key)
            resident.append(key)
        elif cost(key) > resident_limit:
            rejects += 1
        elif twohit and key not in ghost:
            if gcost(key) <= ghost_limit:
                ghost.append(key)
                while sum(map(gcost, ghost)) > ghost_limit:
                    ghost.pop(0)
            rejects += 1
        else:
            if key in ghost:
                ghost.remove(key)
            while sum(map(cost, resident)) + cost(key) > resident_limit:
                resident.pop(0)
                evictions += 1
            resident.append(key)
            admissions += 1
        logical = sum(map(cost, resident)) + sum(map(gcost, ghost))
        assert logical <= budget
        peak = max(peak, logical)
    return dict(hit_sequence=vector, hits=sum(vector), misses=len(keys)-sum(vector),
                resident_evictions=evictions, resident_keys_order_lru_to_mru=resident,
                admissions=admissions, admission_rejects=rejects, peak_logical_bytes=peak)


def main():
    checksums = read("SHA256.json")
    for name, digest in checksums.items():
        assert hashlib.sha256((F / name).read_bytes()).hexdigest() == digest, name
    fixture = read("fixture.json")
    assert fixture["payload_bytes"] == 1024 and fixture["ghost_fraction"] == 0.1
    rows = list(csv.DictReader((F / "workload.csv").open(encoding="utf-8", newline="")))
    normalized = list(csv.DictReader((F / "normalized.csv").open(encoding="utf-8", newline="")))
    assert [r["key"] for r in rows] == fixture["keys"]
    assert len(rows) == len(normalized) == 10
    for i, (row, norm) in enumerate(zip(rows, normalized)):
        assert int(row["seq"]) == int(norm["seq"]) == int(row["source_seq"]) == i
        assert norm["key"] == "real:fixture:" + row["key"]
        assert int(row["size_bytes"]) == int(norm["size_bytes"]) == 1024
        assert row["is_scan"] == "0"
        assert float(norm["ts_s"]) == i
    expected, raw = read("expected.json"), read("raw_example.json")
    output = {"fixture_only": True, "hashes_verified": len(checksums), "original": {}}
    for name in ("lru_all", "lru_twohit"):
        result = oracle(fixture["keys"], fixture["budget_bytes"], name == "lru_twohit")
        for field, value in fixture["expected"][name].items():
            assert result[field] == value, (name, field)
        run = next(r for r in raw["runs"] if r["policy"] == name)
        assert raw["fixture_only"] and run["fixture_only"] and expected["fixture_only"]
        assert run["workload_sha256"] == checksums["workload.csv"]
        assert run["budget_bytes"] == fixture["budget_bytes"]
        assert [r["hit"] for r in run["raw_requests"]] == result["hit_sequence"]
        exp = expected["expected"][name]
        for phase, phase_expected in exp["phases"].items():
            idx = [i for i, row in enumerate(rows) if row["phase"] == phase]
            assert len(idx) == run["phase_lengths"][phase]
            hits = sum(result["hit_sequence"][i] for i in idx)
            assert phase_expected == dict(requests=len(idx), hits=hits, misses=len(idx)-hits)
        for row, record in zip(rows, run["raw_requests"]):
            for field in ("key", "phase"):
                assert row[field] == record[field]
            for field in ("seq", "size_bytes", "is_scan"):
                assert int(row[field]) == record[field]
            assert record["db_select_attempted"] == record["db_select_ok"] == (not record["hit"])
            assert record["status"] == 200
            assert (record["end_ns"]-record["scheduled_ns"])/1e6 == record["latency_ms"]
            assert (record["end_ns"]-record["start_ns"])/1e6 == record["service_ms"]
        measured = [r for r in run["raw_requests"] if r["phase"] != "warmup"]
        misses = sum(not r["hit"] for r in measured)
        assert exp["all_requests"] == len(rows) and exp["all_selects"] == result["misses"]
        assert exp["measured_requests"] == len(measured) and exp["measured_selects"] == misses
        assert exp["measured_reads_per_1000"] == 1000*misses/len(measured)
        assert exp["measured_hit_rate_pct"] == 100*(len(measured)-misses)/len(measured)
        latencies = sorted(r["latency_ms"] for r in measured)
        assert expected["percentile_method"] == "nearest_rank"
        for p in (50, 95, 99):
            assert exp[f"measured_p{p}_ms"] == latencies[math.ceil(p/100*len(latencies))-1]
        result["misses_excluding_warmup"] = misses
        output["original"][name] = result
    counter = read("counterexample.json")
    crows = list(csv.DictReader((F / "counterexample.csv").open(encoding="utf-8", newline="")))
    assert [r["key"] for r in crows] == counter["keys"] == list("aabbaabb")
    assert counter["budget_bytes"] == 2200 and counter["payload_bytes"] == 1024
    for i, row in enumerate(crows):
        assert int(row["seq"]) == i and int(row["size_bytes"]) == 1024
    output["counterexample"] = {}
    for name, exp in counter["expected"].items():
        result = oracle(counter["keys"], counter["budget_bytes"], name == "lru_twohit")
        for field, value in exp.items():
            assert result[field] == value
        output["counterexample"][name] = result
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
