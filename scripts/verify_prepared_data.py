"""Independent S2 data/property audit. Never loads or replays cache policies."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import random

from jsonschema import Draft202012Validator

EXPECTED = {
    ("cluster052", 60000): dict(get_count=58097, gets_count=1903, unique_keys=26026, singleton_keys=16594, timestamp_inversions=7),
    ("cluster052", 12000): dict(get_count=11645, gets_count=355, unique_keys=6396, singleton_keys=4358),
    ("cluster017", 60000): dict(get_count=59938, gets_count=62, unique_keys=17549, singleton_keys=11191),
}
RAW_HASHES = dict(cluster052="52428dc51aa1666949266b81dc2cab9504c3eeb68475b7e661ca735fa3a35392",
                  cluster017="5f7ee16e16c74330c243accd3a5d249b48376f1b0b767cd54c904a86c279d495")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(65536):
            h.update(block)
    return h.hexdigest()


def audit(root, compare=None):
    config = load(Path("measure/scenarios.json"))
    manifest, index = load(root/"manifest.json"), load(root/"scenarios.json")
    schema = load(Path("docs/schemas/contract.schema.json"))
    validator = Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/scenario_descriptor"})
    descriptors = index["descriptors"]
    canonical_config = (json.dumps(config, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n").encode("utf-8")
    config_sha = hashlib.sha256(canonical_config).hexdigest()
    assert index["config_sha256"] == manifest["config_sha256"] == config_sha
    assert len(descriptors) == 26 and Counter(d["layer"] for d in descriptors) == {"sim": 24, "db": 2}
    independent, raw_summary, p02, bases = {}, {}, {}, {}
    for trace, expected_hash in RAW_HASHES.items():
        path = root/f"raw/{trace}.prefix"
        assert path.stat().st_size == 8388608 and digest(path) == expected_hash
        reads, canonical = [], {}
        total_reads = 0
        with path.open("rb") as stream:
            for physical in stream:
                if not physical.endswith(b"\n"):
                    break
                row = next(csv.reader([physical.decode("utf-8")], strict=True))
                assert len(row) == 7
                if row[5].lower() not in ("get", "gets"):
                    continue
                total_reads += 1
                if int(row[3]) > 0:
                    canonical.setdefault(row[1], int(row[3]))
                if len(reads) < 60000:
                    reads.append((Decimal(row[0]), row[1], row[5], int(row[3])))
        assert total_reads == (178423 if trace == "cluster052" else 226790)
        raw_summary[trace] = dict(bytes=path.stat().st_size, sha256=digest(path), eligible_reads=total_reads)
        independent[trace] = reads
        for (which, count), expected in EXPECTED.items():
            if which != trace:
                continue
            sequence = reads[:count]
            frequency = Counter(row[1] for row in sequence)
            operations = Counter(row[2] for row in sequence)
            actual = dict(get_count=operations["get"], gets_count=operations["gets"], unique_keys=len(frequency),
                          singleton_keys=sum(n == 1 for n in frequency.values()),
                          timestamp_inversions=sum(b[0] < a[0] for a, b in zip(sequence, sequence[1:])))
            assert all(actual[key] == value for key, value in expected.items()), (trace, count, actual)
            base_id = f"{trace}-{count}"
            p02[base_id] = dict(expected=expected, actual=actual, matched=True)
            data = io.StringIO(newline="")
            writer = csv.writer(data, lineterminator="\n")
            writer.writerow(["seq", "ts_s", "key", "size_bytes"])
            for i, (timestamp, key, operation, raw_size) in enumerate(sequence):
                # These pinned traces use integral timestamps; preserve source order.
                assert timestamp == int(timestamp)
                writer.writerow([i, str(int(timestamp)), f"real:{trace}:{key}", canonical.get(key, 1024)])
            normalized = data.getvalue().encode("utf-8")
            path = root/manifest["bases"][base_id]["path"]
            assert path.read_bytes() == normalized
            expected_normalized_hash = hashlib.sha256(normalized).hexdigest()
            assert manifest["bases"][base_id]["sha256"] == expected_normalized_hash
            bases[base_id] = dict(path=manifest["bases"][base_id]["path"], sha256=expected_normalized_hash,
                                 profile=manifest["bases"][base_id]["profile"])
    checked_workloads, budgets, controls = {}, {}, []
    by_id = {d["scenario_id"]: d for d in descriptors}
    for descriptor in descriptors:
        validator.validate(descriptor)
        assert descriptor["config_sha256"] == config_sha
        trace, layer = descriptor["trace_id"], descriptor["layer"]
        lengths = config[layer]["phase_lengths"]
        n = sum(lengths.values())
        base_id = f"{trace}-{n}"
        assert manifest["scenario_metadata"][descriptor["scenario_id"]]["base_id"] == base_id
        keys = {f"real:{trace}:{r[1]}" for r in independent[trace][:n]}
        costs = [1024+len(key.encode("utf-8"))+64 for key in keys]
        working, maximum = sum(costs), max(costs)
        minimum = 16*maximum
        while minimum-int(Decimal("0.10")*minimum) < 16*maximum:
            minimum += 1
        nominal = int(Decimal(str(descriptor["capacity_fraction"]))*working)
        effective = max(nominal, minimum)
        reserve = int(Decimal("0.10")*effective)
        assert descriptor["base_working_set_bytes"] == working
        assert descriptor["max_base_entry_cost_bytes"] == maximum
        assert descriptor["nominal_budget_bytes"] == nominal
        assert descriptor["minimum_budget_bytes"] == minimum
        assert descriptor["budget_bytes"] == effective
        assert descriptor["minimum_budget_adjusted"] == (effective != nominal)
        assert descriptor["ghost_reserve_bytes"] == reserve
        assert descriptor["resident_budget_twohit_bytes"] == effective-reserve >= 16*maximum
        budget_id = f"{trace}/{layer}/{descriptor['capacity_fraction']}"
        budgets[budget_id] = {key: descriptor[key] for key in ("base_working_set_bytes", "max_base_entry_cost_bytes",
                                "nominal_budget_bytes", "minimum_budget_bytes", "budget_bytes", "minimum_budget_adjusted",
                                "ghost_reserve_bytes", "resident_budget_twohit_bytes")}
        companion = manifest["scenario_metadata"][descriptor["scenario_id"]]
        control = by_id[companion["matched_control_id"]]
        for key in ("trace_id", "layer", "phase_lengths", "seed", "policies", "budget_bytes", "capacity_fraction",
                    "concurrency", "offered_rps", "config_sha256"):
            assert descriptor[key] == control[key], (descriptor["scenario_id"], key)
        assert control["scan_fraction"] == 0
        controls.append(dict(scenario_id=descriptor["scenario_id"], matched_control_id=control["scenario_id"]))
        relative = descriptor["workload_path"]
        assert not Path(relative).is_absolute() and ".." not in Path(relative).parts
        assert digest(root/relative) == descriptor["workload_sha256"]
        if relative in checked_workloads:
            continue
        payload = (root/relative).read_bytes()
        assert b"\r" not in payload and not payload.startswith(b"\xef\xbb\xbf")
        rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8"))))
        assert len(rows) == n
        offsets = list(range(lengths["scan"]))
        random.Random(20261127).shuffle(offsets)
        selected = set(offsets[:int(Decimal(str(descriptor["scan_fraction"]))*lengths["scan"])])
        scan_start = lengths["warmup"]+lengths["pre"]
        histogram, generated = Counter(), []
        phase_end, phase_by_seq = 0, []
        for phase in ("warmup", "pre", "scan", "post"):
            phase_by_seq.extend([phase]*lengths[phase])
            assert manifest["workloads"][relative]["phase_boundaries"][phase] == dict(
                start_seq=phase_end, end_seq_exclusive=phase_end+lengths[phase])
            phase_end += lengths[phase]
        for i, row in enumerate(rows):
            assert int(row["seq"]) == i and row["phase"] == phase_by_seq[i]
            assert int(row["size_bytes"]) == 1024
            injected = phase_by_seq[i] == "scan" and (i-scan_start) in selected
            assert int(row["is_scan"]) == int(injected)
            if injected:
                assert row["key"] == f"scan:{trace}-{layer}:20261127:{i-scan_start}"
                assert row["source_seq"] == ""
                generated.append(row["key"])
                histogram[str(len(row["key"].encode("utf-8")))] += 1
            else:
                assert row["key"] == f"real:{trace}:{independent[trace][i][1]}"
                assert int(row["source_seq"]) == i
        assert len(set(generated)) == len(generated) == len(selected)
        assert not set(generated).intersection(keys)
        counts = Counter(row["key"] for row in rows)
        assert all(counts[key] == 1 for key in generated)
        assert dict(histogram) == manifest["workloads"][relative]["generated_key_utf8_bytes_histogram"]
        assert len(selected) == manifest["workloads"][relative]["replacement_count"]
        encode_positions = lambda v: hashlib.sha256(json.dumps(v, separators=(",", ":")).encode("ascii")).hexdigest()
        assert descriptor["replacement_permutation_sha256"] == encode_positions(offsets)
        assert descriptor["replacement_positions_sha256"] == encode_positions(sorted(selected))
        checked_workloads[relative] = dict(sha256=descriptor["workload_sha256"], requests=n,
                                          scan_fraction=descriptor["scan_fraction"], replacement_count=len(selected))
    assert len(checked_workloads) == 10 and len(budgets) == 7
    comparison = None
    if compare:
        relatives = ["manifest.json", "scenarios.json"]+[x["path"] for x in bases.values()]+list(checked_workloads)
        for relative in relatives:
            assert (root/relative).read_bytes() == (compare/relative).read_bytes(), relative
        comparison = dict(scientific_files_byte_identical=len(relatives), descriptors_identical=True,
                          excluded_generation_metadata=["acquisition.json", "raw/*.acquisition.json"])
    return dict(stage="S2", kind="real-data-preparation-verification-not-benchmark", verdict="PASS",
                raw=raw_summary, p02=p02, normalized_bases=bases, budgets=budgets,
                descriptors=len(descriptors), sim_descriptors=24, db_descriptors=2,
                workloads=checked_workloads, matched_controls=controls, reproducibility=comparison)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--compare-dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("docs/s2/real_validation.json"))
    args = parser.parse_args()
    result = audit(args.data_dir, args.compare_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": result["verdict"], "descriptors": result["descriptors"],
                      "workloads": len(result["workloads"]), "budgets": len(result["budgets"]),
                      "reproducibility": result["reproducibility"]}, indent=2))


if __name__ == "__main__":
    main()
