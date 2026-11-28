"""S3 development check for ONE fixed condition; not a benchmark orchestrator."""
import argparse
import gzip
import json
from pathlib import Path
import time

from cachepol.contracts import validate_record
from cachepol.simulator import COUNTERS, NULL_REQUEST, PHASES, run
from cachepol.storage import sha256_file, write_json

CONDITION = "cluster052-sim-c05-s25"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit(summary, output):
    """Stream every raw request/event; do not retain all records in memory."""
    validate_record("run", summary)
    folder = (output/summary["request_log"]).parent
    snapshots = load(folder/"snapshots.json")
    metrics = load(folder/"metrics.json")["scientific"]
    for snapshot in snapshots.values():
        validate_record("snapshot", snapshot)
    assert len(snapshots) == 5 and snapshots["initial"]["requests"] == 0
    phase_hits = {p: 0 for p in PHASES}
    phase_counts = {p: 0 for p in PHASES}
    peaks, previous = {}, snapshots["initial"]
    reserve = summary["scenario"]["ghost_reserve_bytes"] if summary["policy"] == "lru_twohit" else 0
    with gzip.open(folder/"requests.jsonl.gz", "rt", encoding="utf-8") as requests, \
            gzip.open(folder/"events.jsonl.gz", "rt", encoding="utf-8") as events:
        for seq, (raw, event_raw) in enumerate(zip(requests, events, strict=True)):
            record, event = json.loads(raw), json.loads(event_raw)
            validate_record("request", record)
            assert record["seq"] == event["seq"] == seq
            phase = record["phase"]
            assert event["phase"] == phase
            assert all(record[k] is None and record["unavailable_reasons"][k] for k in NULL_REQUEST)
            state = event["scalars"]
            assert state["requests"] == seq+1
            assert state["hits"]+state["misses"] == state["requests"]
            assert state["completed_misses"] == state["misses"]
            assert all(state[k] >= previous[k] for k in COUNTERS)
            opening = previous["resident_bytes"]+previous["ghost_bytes"]
            mutation_totals = [opening]
            for resident, ghost in event["memory_mutations"]:
                assert 0 <= resident <= summary["budget_bytes"]-reserve and 0 <= ghost <= reserve
                mutation_totals.append(resident+ghost)
            assert event["request_peak_logical_bytes"] == max(mutation_totals)
            peaks[phase] = max(peaks.get(phase, opening), max(mutation_totals))
            assert state["resident_bytes"]+state["ghost_bytes"] <= summary["budget_bytes"]
            phase_counts[phase] += 1
            phase_hits[phase] += int(record["hit"])
            previous = state
    assert sum(phase_counts.values()) == 60000
    for phase in PHASES:
        result = summary["phase_summaries"][phase]
        validate_record("phase_summary", result)
        assert phase_counts[phase] == result["request_count"]
        assert phase_hits[phase] == result["hits"]
        assert result["misses"] == result["modeled_backend_reads"] == phase_counts[phase]-phase_hits[phase]
        assert result["peak_logical_bytes"] == peaks[phase]
    observations = load(folder/"windows.json")
    assert observations["matched_control"]["scenario_id"] == "cluster052-sim-c05-s00"
    assert observations["matched_control"]["repeat"] == 1
    assert len(observations["windows"]) == 30
    assert sum(w["hits"] for w in observations["windows"]) == phase_hits["post"]
    for i, window in enumerate(observations["windows"]):
        assert window["window_index"] == i and window["start_offset"] == i*1000
        assert window["end_offset_exclusive"] == (i+1)*1000
        assert window["complete"] and window["request_count"] == window["hits"]+window["misses"] == 1000
        assert window["hit_rate"] == window["hits"]/1000
    for filename, digest in load(folder/"integrity.json").items():
        assert sha256_file(folder/filename) == digest
    assert metrics["totals"]["all"]["request_count"] == 60000
    assert metrics["totals"]["measured"]["request_count"] == 50000
    assert summary["recovery"] is None and summary["unavailable_reasons"]["recovery"]
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--evidence-path", required=True, type=Path)
    args = parser.parse_args()
    if args.output_dir.exists() or args.evidence_path.exists():
        parser.error("select fresh output and evidence paths; existing evidence is immutable")
    scenarios = load(args.data_dir/"scenarios.json")["descriptors"]
    descriptor = next(d for d in scenarios if d["scenario_id"] == CONDITION)
    assert descriptor["phase_lengths"] == dict(warmup=10000, pre=10000, scan=10000, post=30000)
    cases = []
    for policy in ("lru_all", "lru_twohit", "lfu_all"):
        started = time.perf_counter()
        summary = run(descriptor, args.data_dir/descriptor["workload_path"], policy, 1, args.output_dir)
        run_s = time.perf_counter()-started
        audit_started = time.perf_counter()
        metrics = audit(summary, args.output_dir)
        audit_s = time.perf_counter()-audit_started
        folder = (args.output_dir/summary["request_log"]).parent
        manifest_path = folder.with_suffix(".json")
        files = [manifest_path]+sorted(p for p in folder.iterdir() if p.is_file())
        case = dict(policy=policy, repeat=1, summary_path=manifest_path.as_posix(),
                    elapsed_run_s=run_s, audit_s=audit_s, replay_wall_s=summary["wall_s"],
                    measured_wall_s=summary["measured_wall_s"], raw_output_bytes=sum(p.stat().st_size for p in files),
                    files={p.name: dict(bytes=p.stat().st_size, sha256=sha256_file(p)) for p in files},
                    all_requests=60000, measured_requests=50000, totals=metrics["totals"],
                    phase_peaks={p: summary["phase_summaries"][p]["peak_logical_bytes"] for p in PHASES},
                    peak_sampled_rss_bytes=summary["system_measurements"]["peak_sampled_rss_bytes"],
                    hot_set=metrics["hot_set"], windows=30, raw_request_and_event_records_checked=60000,
                    commit=summary["commit"], metadata=summary["system_measurements"], audit="PASS")
        cases.append(case)
        print(json.dumps(dict(policy=policy, elapsed_run_s=run_s, audit_s=audit_s,
                              bytes=case["raw_output_bytes"], audit="PASS")), flush=True)
    # Equal 120 runs/policy. Illustrative extrapolation, not a pilot guarantee.
    estimate = dict(runs=360, requests=21600000, method="120 runs per policy times one observed run per policy",
                    estimated_run_s=120*sum(c["elapsed_run_s"] for c in cases),
                    estimated_raw_bytes=120*sum(c["raw_output_bytes"] for c in cases),
                    run_s_range=[360*min(c["elapsed_run_s"] for c in cases), 360*max(c["elapsed_run_s"] for c in cases)],
                    raw_bytes_range=[360*min(c["raw_output_bytes"] for c in cases), 360*max(c["raw_output_bytes"] for c in cases)],
                    caveat="One trace/capacity/pollution condition; excludes orchestration and post-run audit; other conditions and hardware vary.")
    write_json(args.evidence_path, dict(stage="S3", evidence_class="DEVELOPMENT_ONLY", condition=CONDITION,
                                       workload_sha256=descriptor["workload_sha256"], budget_bytes=descriptor["budget_bytes"],
                                       policies=cases, full_matrix_estimate_only=estimate, official_runs=0))
    print(json.dumps(estimate), flush=True)


if __name__ == "__main__":
    main()
