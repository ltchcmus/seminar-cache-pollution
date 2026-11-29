"""Independently replay the complete frozen matrix and trace its published values."""
import argparse
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import gzip
import hashlib
from itertools import product
import json
from math import ceil, isclose
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path.cwd()))
from tests.independent_science.reference import Reference


PHASES = ("warmup", "pre", "scan", "post")
POLICIES = ("lru_all", "lru_twohit", "lfu_all")
STATS = ("median", "minimum", "maximum", "q1", "q3", "iqr", "spread")
PHASE_COUNTERS = {
    "admissions": "admissions", "rejects": "admission_rejects",
    "admission_rejects_first_touch": "admission_rejects_first_touch",
    "admission_rejects_oversized_resident": "admission_rejects_oversized_resident",
    "admission_rejects_oversized_ghost": "admission_rejects_oversized_ghost",
    "duplicate_completions": "duplicate_completions", "resident_evictions": "evictions",
    "evicted_bytes": "evicted_bytes", "ghost_evictions": "ghost_evictions",
    "ghost_evicted_bytes": "ghost_evicted_bytes",
}


def data(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(encoding="utf8", newline="") as source:
        return list(csv.DictReader(source))


def check(value, expected, context):
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        good = value not in ("", None) and isclose(float(value), expected, rel_tol=1e-12, abs_tol=1e-12)
    else:
        good = value == expected
    if not good:
        raise AssertionError(f"{context}: expected {expected!r}, saw {value!r}")


def numeric(row, key, expected):
    check(row[key], "" if expected is None else expected, (row.get("scenario_id"), row.get("policy"), row.get("repeat"), row.get("metric"), key))


def unique(records, identity):
    result = {identity(row): row for row in records}
    assert len(result) == len(records), "duplicate identity"
    return result


def describe(values):
    seen = sorted(value for value in values if value is not None)
    count = len(seen)
    result = dict(n_total=len(values), n=count, n_missing=len(values)-count)
    if not seen:
        return result | dict.fromkeys(STATS)

    def quartile(index):
        low, rem = divmod((count-1)*index, 4)
        right = min(low+1, count-1)
        return (seen[low]*(4-rem) + seen[right]*rem)/4

    return result | dict(median=quartile(2), minimum=seen[0], maximum=seen[-1],
                         q1=quartile(1), q3=quartile(3), iqr=quartile(3)-quartile(1),
                         spread=seen[-1]-seen[0])


def frozen_cells():
    sim = product(("cluster017", "cluster052"), (1, 5, 10), (0, 10, 25, 50), POLICIES)
    db = product(("cluster052",), (5,), (0, 25), POLICIES[:2])
    return {(layer, f"{trace}-{layer}-c{budget:02d}-s{scan:02d}", policy, repeat)
            for layer, matrix in (("sim", sim), ("db", db))
            for trace, budget, scan, policy in matrix for repeat in range(1, 6)}


@lru_cache
def workload(path, expected_digest):
    check(hashlib.sha256(path.read_bytes()).hexdigest(), expected_digest, path)
    result = []
    for seq, row in enumerate(rows(path)):
        assert int(row["seq"]) == seq and int(row["size_bytes"]) == 1024
        result.append((row["phase"], row["key"], int(row["size_bytes"]), int(row["is_scan"])))
    return result


@lru_cache
def expectation(path, digest, policy, budget):
    source = workload(path, digest)
    engine = Reference(policy, budget)
    hits = bytearray()
    closing = {}
    peak = 0
    for i, (phase, key, size, _) in enumerate(source):
        hits.append(engine.request(key, size))
        peak = max(peak, engine.used + engine.markers)
        if i+1 == len(source) or source[i+1][0] != phase:
            closing[phase] = (sorted(engine.resident), sorted(engine.ghost), engine.used, engine.markers, peak,
                              engine.evictions, engine.ghost_evictions)
            peak = engine.used + engine.markers
    return hits, closing


def replay(root, inputs, run, raw_path):
    scenario = run["scenario"]
    path = inputs / scenario["workload_path"]
    source = workload(path, run["workload_sha256"])
    expected_hits, closing = expectation(path, run["workload_sha256"], run["policy"], run["budget_bytes"])
    bundle = (root / raw_path).with_suffix("")
    snapshots = data(bundle / "snapshots.json")
    db = run["layer"] == "db"
    sql = data(bundle / "sql.json") if db else {}
    phase_counts = {phase: Counter() for phase in PHASES}
    latency = {phase: [] for phase in PHASES}
    req_path = root / run["request_log"]
    with gzip.open(req_path, "rt", encoding="utf8") as stream:
        for seq, (record, request, hit) in enumerate(zip(map(json.loads, stream), source, expected_hits, strict=True)):
            phase, key, size, is_scan = request
            assert (record["seq"], record["phase"], record["key"], record["size_bytes"], record["is_scan"]) == (seq, phase, key, size, is_scan), (raw_path, seq)
            assert record["hit"] is bool(hit), (raw_path, seq, key, "policy decision")
            counts = phase_counts[phase]
            counts["request_count"] += 1
            counts["hits"] += hit
            counts["misses"] += 1-hit
            counts["requested_bytes"] += size
            counts["hit_bytes"] += size*hit
            if db:
                assert record["status"] == 200 and record["db_select_attempted"] is (not hit) and record["db_select_ok"] is (not hit), (raw_path, seq)
                elapsed = (record["end_ns"]-record["start_ns"])/1e6
                check(record["latency_ms"], elapsed, (raw_path, seq, "HTTP latency"))
                latency[phase].append(elapsed)
            else:
                assert all(record[k] is None and record["unavailable_reasons"][k] for k in
                           ("status", "db_select_attempted", "db_select_ok", "latency_ms", "http_roundtrip_ms")), (raw_path, seq)
    phase_metrics = {}
    before = snapshots["initial"]
    elapsed = 0
    hot_counts = Counter(key for phase, key, _, _ in source if phase == "pre")
    hot = set(sorted(hot_counts, key=lambda key: (-hot_counts[key], key))[:ceil(len(hot_counts)/100)])
    cached_pre = hot & set(closing["pre"][0])
    retention = {}
    measured = Counter()
    measured_latency = []
    for phase in PHASES:
        close = snapshots["after_"+phase]
        resident, markers, used, ghost, peak, evictions, ghost_evictions = closing[phase]
        assert (close["resident_keys"], close["ghost_keys"], close["resident_bytes"], close["ghost_bytes"],
                close["evictions"], close["ghost_evictions"]) == (resident, markers, used, ghost, evictions, ghost_evictions), (raw_path, phase)
        raw = run["phase_summaries"][phase]
        counts = phase_counts[phase]
        n = counts["request_count"]
        duration = (raw["wall_end_ns"]-raw["wall_start_ns"])/1e9
        assert duration > 0
        values = dict(counts)
        values.update(successes=n, errors=0, modeled_backend_reads=counts["misses"] if not db else None,
                      peak_logical_bytes=peak, duration_s=duration)
        calls = sql[phase]["after"]["calls"]-sql[phase]["before"]["calls"] if db else None
        if db:
            assert calls == sql[phase]["calls_delta"] == counts["misses"], (raw_path, phase)
        values.update(db_select_attempts=calls, db_select_ok=calls)
        ordered = sorted(latency[phase])
        for percent in (50, 95, 99):
            values[f"latency_p{percent}_ms"] = ordered[(len(ordered)*percent+99)//100-1] if ordered else None
        for metric, key in PHASE_COUNTERS.items():
            values[metric] = close[key]-before[key]
        for metric, value in values.items():
            check(raw[metric], value, (raw_path, phase, metric))
        phase_metrics[phase] = values
        before = close
        if phase != "warmup":
            measured.update(counts)
            measured_latency.extend(ordered)
            elapsed += duration
            retention[f"hot_retention_{phase}"] = len(cached_pre & set(resident))/len(cached_pre) if cached_pre else None

    check(run["measured_wall_s"], elapsed, (raw_path, "measured phase span"))
    n = measured["request_count"]
    misses = measured["misses"]
    values = dict(measured)
    values.update(successes=n, errors=0, hit_rate=measured["hits"]/n, miss_rate=misses/n,
                  byte_hit_rate=measured["hit_bytes"]/measured["requested_bytes"], failure_rate=0,
                  throughput_rps=n/elapsed, resident_bytes=closing["post"][2], ghost_bytes=closing["post"][3],
                  peak_logical_bytes=max(p[4] for p in closing.values()),
                  measured_peak_logical_bytes=max(closing[p][4] for p in PHASES[1:]),
                  peak_rss_bytes=max((r["peak_rss_bytes"] for r in run["phase_summaries"].values()
                                      if r["peak_rss_bytes"] is not None), default=None), **retention)
    for key in ("modeled_backend_reads", "db_select_attempts", "db_select_ok"):
        applies = (key != "modeled_backend_reads") == db
        values[key] = misses if applies else None
        values[f"{key}_per_1000"] = misses*1000/n if applies else None
    measured_latency.sort()
    for percent in (50, 95, 99):
        values[f"latency_p{percent}_ms"] = measured_latency[(len(measured_latency)*percent+99)//100-1] if db else None
    for metric in (*PHASE_COUNTERS, "cpu_s"):
        samples = [run["phase_summaries"][p][metric] for p in PHASES[1:]]
        values[metric] = sum(samples) if None not in samples else None
    width = scenario["recovery_window"]
    post = expected_hits[-scenario["phase_lengths"]["post"]:]
    windows = [sum(post[i:i+width]) for i in range(0, len(post), width)]
    assert len(windows) == 30
    return values, phase_metrics, windows


def phase_and_recovery(root, run_data, inputs, per_run, phase_rows, recovery_rows, window_rows):
    controls = unique(list(run_data.values()), lambda v: v["identity"])
    raw_expected = {}
    for raw_path, record in run_data.items():
        run = record["run"]
        d = run["scenario"]
        layer, _, policy, repeat = record["identity"]
        zero_name = run["scenario_id"][:-2] + "00"
        control = controls[(layer, zero_name, policy, repeat)]
        assert control["run"]["budget_bytes"] == run["budget_bytes"]
        width = d["recovery_window"]
        windows = record["windows"]
        control_windows = control["windows"]
        qualifies = [20*hits >= 19*baseline for hits, baseline in zip(windows, control_windows, strict=True)]
        finish = next(((i+3)*width for i in range(28) if all(qualifies[i:i+3])), None)
        selected = recovery_rows[raw_path]
        check(selected["control_path"], control["path"], (raw_path, "control"))
        check(selected["matched_control_scenario_id"], zero_name, (raw_path, "control scenario"))
        numeric(selected, "recovery_requests", finish)
        numeric(selected, "censor_limit", len(windows)*width)
        check(selected["status"], "censored" if finish is None else "recovered", (raw_path, "recovery"))
        assert json.loads(selected["zero_control_windows"]) == [i for i,h in enumerate(control_windows) if not h]
        gaps = json.loads(selected["post_window_hit_rate_gaps_pp"])
        for i, (value, baseline, gap) in enumerate(zip(windows, control_windows, gaps, strict=True)):
            window = window_rows[(raw_path, i)]
            numeric(window, "hit_rate", value/width)
            numeric(window, "control_hit_rate", baseline/width)
            numeric(window, "end_offset_exclusive", (i+1)*width)
            check(window["recovery_status"], selected["status"], (raw_path, i))
            check(gap, 100*(value-baseline)/width, (raw_path, i, "hit-rate gap"))
            assert window["control_path"] == control["path"]
        record["control"] = control["path"]
        expected = record["values"] | {"recovery_requests": finish}
        export = per_run[raw_path]
        assert expected.keys() == export.keys(), (raw_path, "metric inventory")
        for metric, value in expected.items():
            numeric(export[metric], "value", value)
            raw_expected[(raw_path, metric)] = value
        recorded_phases = phase_rows[raw_path]
        for phase, supported in record["phase_metrics"].items():
            frozen = run["phase_summaries"][phase]
            tracked = {k:v for k,v in frozen.items() if k != "unavailable_reasons"}
            assert set(tracked) == set(recorded_phases[phase]), (raw_path, phase, "phase CSV inventory")
            for metric, value in (tracked | supported).items():
                numeric(recorded_phases[phase][metric], "value", value)
    return raw_expected


def group_stats(run_data, expected, per_run, summary, paired, paired_summary, recovery_summary):
    cell_values = defaultdict(list)
    for raw_path, record in run_data.items():
        layer, scenario, policy, _ = record["identity"]
        for metric in per_run[raw_path]:
            cell_values[(layer, scenario, policy, metric)].append((raw_path, expected[raw_path, metric]))
    assert summary.keys() == cell_values.keys()
    for cell, series in cell_values.items():
        row = summary[cell]
        for name, value in describe([value for _, value in series]).items():
            numeric(row, name, value)
        paths = {path for path, _ in series}
        if cell[-1] == "recovery_requests":
            paths |= {run_data[p]["control"] for p in paths}
        assert set(json.loads(row["raw_paths"])) == paths, cell
    repeats = unique(list(run_data.values()), lambda record: record["identity"])
    expected_pairs = {}
    pair_groups = defaultdict(list)
    for raw_path, record in run_data.items():
        layer, scenario, policy, repeat = record["identity"]
        if policy == "lru_all":
            continue
        other = repeats[(layer, scenario, "lru_all", repeat)]["path"]
        for metric, export in per_run[raw_path].items():
            key = (layer, scenario, policy, repeat, metric)
            baseline, change = expected[other, metric], expected[raw_path, metric]
            delta = None if baseline is None or change is None else change-baseline
            rate = export["unit"] == "fraction"
            stats = dict(delta=delta, percentage_points=delta*100 if rate and delta is not None else None,
                         relative_change_pct=100*delta/baseline if baseline and delta is not None else None,
                         reduction_pct=-100*delta/baseline if baseline and delta is not None else None)
            expected_pairs[key] = (other, raw_path, baseline, change, stats)
            for method, value in stats.items():
                pair_groups[(layer, scenario, policy, metric, method)].append((other, raw_path, value))
    assert paired.keys() == expected_pairs.keys() and paired_summary.keys() == pair_groups.keys()
    for key, (other, raw_path, baseline, change, stats) in expected_pairs.items():
        row = paired[key]
        assert (row["baseline_policy"], row["baseline_path"], row["change_path"]) == ("lru_all", other, raw_path)
        for metric, value in (dict(baseline=baseline, change=change) | stats).items():
            numeric(row, metric, value)
    for key, series in pair_groups.items():
        row = paired_summary[key]
        for metric, value in describe([value for _, _, value in series]).items():
            numeric(row, metric, value)
        paths = {p for a, b, _ in series for p in (a,b)}
        if key[-2] == "recovery_requests":
            paths |= {run_data[p]["control"] for p in paths}
        assert set(json.loads(row["raw_paths"])) == paths, key
    groups = {key[:-1]: value for key, value in cell_values.items() if key[-1] == "recovery_requests"}
    assert recovery_summary.keys() == groups.keys()
    for key, series in groups.items():
        row = recovery_summary[key]
        values = [value for _, value in series if value is not None]
        for metric, value in dict(total_runs=len(series), recovered_runs=len(values), censored_runs=len(series)-len(values),
                                  unavailable_runs=0, recovery_rate=len(values)/len(series)).items():
            numeric(row, metric, value)
        for metric, value in describe(values).items():
            numeric(row, "conditional_"+metric, value)
        assert set(json.loads(row["raw_paths"])) == {p for path, _ in series for p in (path, run_data[path]["control"])}, key


def condition(row):
    return row["layer"], row["scenario_id"], row["policy"]


def review_claims_and_figures(root, run_data, tables, window_records):
    claims = rows(root/"claims.csv")
    found = set()
    ids = set()
    verified = "verified_official_core"
    for claim in claims:
        file = claim["summary_file"]
        index = int(claim["summary_row"])
        assert 1 <= index <= len(tables[file])
        row = tables[file][index-1]
        assert condition(claim) == condition(row)
        recovery = file.endswith("/recovery_summary.csv")
        metric = claim["metric"] if recovery else "median"
        assert claim["value"] == row[metric]
        if not recovery:
            assert claim["spread"] == row["spread"] and claim["unit"] == row["unit"]
            assert claim["sample_count"] == row["n"]
            expected_metric = row["metric"] + (":" + row["statistic"] if file.endswith("/paired_summary.csv") else "")
            assert claim["metric"] == expected_metric
        paths = json.loads(claim["source_artifact_paths"])
        assert paths == json.loads(row["raw_paths"]) == json.loads(claim["raw_paths"])
        assert paths and all(path in run_data for path in paths)
        assert json.loads(claim["source_run_ids"]) == [run_data[p]["id"] for p in paths]
        assert claim["figure_path"] == "figures/plot_data.json" and claim["verification_status"] == verified
        key = file, index, metric
        assert key not in found and claim["claim_id"] not in ids
        found.add(key)
        ids.add(claim["claim_id"])
    expected = {(file, i, metric)
                for file, table in tables.items() for i in range(1, len(table)+1)
                for metric in (["recovered_runs", "censored_runs", "unavailable_runs", "recovery_rate", "conditional_median"]
                               if file.endswith("/recovery_summary.csv") else ["median"])}
    assert found == expected and (root/"evaluation/claims.csv").read_bytes() == (root/"claims.csv").read_bytes()

    mapping = data(root/"figures/plot_data.json")
    spec = {
        "hit_rate": ("Hit rate (fraction)", {"hit_rate"}),
        "modeled_reads": ("Modeled reads / 1000 requests", {"modeled_backend_reads_per_1000"}),
        "actual_selects": ("SELECT attempts / 1000 requests", {"db_select_attempts_per_1000"}),
        "capacity": ("Hit rate (fraction)", {"hit_rate"}),
        "hot_retention": ("Pre-cached hot keys retained (fraction)", {f"hot_retention_{phase}" for phase in PHASES[1:]}),
        "http_latency": ("Per-run latency percentile (ms)", {f"latency_p{p}_ms" for p in (50,95,99)}),
        "logical_memory": ("Logical bytes", {"resident_bytes", "ghost_bytes", "peak_logical_bytes"}),
        "paired_changes": ("Change − LRU (percentage points)", {"hit_rate"}),
        "recovery": ("Window hit rate (fraction)", set()),
        "tradeoffs": ("Backend reads / 1000 requests", set()),
    }
    assert {(f["layer"], f["figure"]) for f in mapping["figures"]} == set(product(("sim", "db"), spec))
    point_count = 0
    summary = tables["evaluation/summary.csv"]
    pairs = tables["evaluation/paired_summary.csv"]
    for figure in mapping["figures"]:
        layer, name = figure["layer"], figure["figure"]
        ylabel, metrics = spec[name]
        assert figure["ylabel"] == ylabel and not figure["watermark"]
        x = {"capacity": "Capacity (% of base bytes)", "recovery": "Post requests",
             "tradeoffs": "Pre-cached hot keys retained (fraction)"}.get(name, "Scan pollution (%)")
        assert figure["xlabel"] == x
        if name == "recovery":
            source = [r for r in window_records if r["layer"] == layer]
        elif name == "paired_changes":
            source = [r for r in pairs if r["layer"] == layer and r["metric"] in metrics and r["statistic"] == "percentage_points"]
        elif name == "tradeoffs":
            backend = "modeled_backend_reads_per_1000" if layer == "sim" else "db_select_attempts_per_1000"
            a = {condition(r):r for r in summary if r["layer"] == layer and r["metric"] == "hot_retention_scan" and r["median"] != ""}
            b = {condition(r):r for r in summary if r["layer"] == layer and r["metric"] == backend and r["median"] != ""}
            source = [r for key in a.keys() & b.keys() for r in (a[key], b[key])]
        else:
            source = [r for r in summary if r["layer"] == layer and r["metric"] in metrics]
        serialize = lambda records: Counter(tuple(sorted(r.items())) for r in records)
        assert serialize(source) == serialize(figure["points"]), (layer, name, "wrong figure observations")
        stem = root/"figures"/f"{layer}_{name}"
        with stem.with_suffix(".png").open("rb") as png:
            assert png.read(8) == b"\x89PNG\r\n\x1a\n"
        assert "<svg " in stem.with_suffix(".svg").read_text(encoding="utf-8")
        point_count += len(source)
    assert len(mapping["figures"]) == 20
    return len(claims), len(mapping["figures"]), point_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    start = monotonic()
    root, inputs = args.results, args.inputs
    experiment = data(root/"manifests/experiment.json")
    expected_sha = "229d327f4a4653891805eb81c3e95fc902a2afc4"
    assert experiment["purpose"] == "official" and experiment["environment"]["commit"] == expected_sha
    assert experiment["plan_sha256"] == "3b1ab01ac121a29ea4cfd26ad005aa3edd5e62d0cf5bb1101babc9f545732d94"
    plan = experiment["plan"]["runs"]
    identities = {(a["layer"], a["scenario_id"], a["policy"], a["repeat"]) for a in plan}
    assert len(plan) == len(identities) == 380 and identities == frozen_cells()
    per_run = defaultdict(dict)
    for row in rows(root/"evaluation/per_run_metrics.csv"):
        assert row["metric"] not in per_run[row["raw_path"]]
        per_run[row["raw_path"]][row["metric"]] = row
    phase_rows = defaultdict(lambda: defaultdict(dict))
    for row in rows(root/"evaluation/phase_metrics.csv"):
        metrics = phase_rows[row["raw_path"]][row["phase"]]
        assert row["metric"] not in metrics
        metrics[row["metric"]] = row
    recovery = unique(rows(root/"evaluation/recovery.csv"), lambda r:r["raw_path"])
    windows = rows(root/"evaluation/phase_windows.csv")
    window_rows = unique(windows, lambda r:(r["raw_path"], int(r["window_index"])))
    tables = {"evaluation/"+name+".csv": rows(root/"evaluation"/(name+".csv"))
              for name in ("summary", "paired_summary", "recovery_summary")}
    summary = unique(tables["evaluation/summary.csv"], lambda r:(*condition(r),r["metric"]))
    paired = unique(rows(root/"evaluation/paired_comparisons.csv"), lambda r:(*condition(r),int(r["repeat"]),r["metric"]))
    paired_summary = unique(tables["evaluation/paired_summary.csv"], lambda r:(*condition(r),r["metric"],r["statistic"]))
    recovery_summary = unique(tables["evaluation/recovery_summary.csv"], condition)
    run_data = {}
    decisions = Counter()
    for entry in plan:
        receipt = data(root/"manifests"/f"run_{entry['order']:03d}.json")
        assert (receipt["run_id"], receipt["status"]) == (entry["run_id"], "ok")
        path = receipt["summary"]
        run = data(root/path)
        assert run["commit"] == expected_sha and run["system_measurements"]["machine_session_id"] == experiment["machine_session_id"]
        identity = run["layer"], run["scenario_id"], run["policy"], run["repeat"]
        assert identity == (entry["layer"], entry["scenario_id"], entry["policy"], entry["repeat"]) and path not in run_data
        assert run["budget_bytes"] == entry["budget_bytes"] and run["workload_sha256"] == entry["workload_sha256"]
        metrics, phases, post = replay(root, inputs, run, path)
        assert sum(phase["request_count"] for phase in phases.values()) == entry["request_count"]
        run_data[path] = dict(path=path, id=entry["run_id"], run=run, identity=identity, values=metrics, phase_metrics=phases, windows=post)
        decisions[run["layer"]] += entry["request_count"]
        if len(run_data) % 20 == 0:
            print(f"Recomputed {len(run_data)}/{len(plan)} complete runs", flush=True)
    assert decisions == {"sim": 21600000, "db": 240000}
    assert run_data.keys() == per_run.keys() == phase_rows.keys() == recovery.keys()
    assert window_rows.keys() == set(product(run_data, range(30)))
    expected = phase_and_recovery(root, run_data, inputs, per_run, phase_rows, recovery, window_rows)
    group_stats(run_data, expected, per_run, summary, paired, paired_summary, recovery_summary)
    claims, figures, points = review_claims_and_figures(root, run_data, tables, windows)
    receipt = dict(status="PASS", source_sha=expected_sha, machine_session=experiment["machine_session_id"],
                   run_count=len(run_data), request_decisions=dict(decisions), distinct_policy_replays=expectation.cache_info().misses,
                   oracle_repeat_hits_cached=expectation.cache_info().hits, checked_per_run_metrics=len(expected),
                   checked_phase_rows=sum(len(metrics) for phases in phase_rows.values() for metrics in phases.values()),
                   summary_rows=len(summary), paired_rows=len(paired), paired_summary_rows=len(paired_summary),
                   recovery_rows=len(recovery), recovery_summary_rows=len(recovery_summary), windows=len(windows),
                   claims=claims, figures=figures, figure_input_rows=points, seconds=monotonic()-start)
    args.receipt.write_text(json.dumps(receipt,indent=2)+"\n", encoding="utf8")
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
