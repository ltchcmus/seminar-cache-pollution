"""Compare two officially verified frozen bundles without pooling observations."""
import argparse
import csv
import gzip
import itertools
import json
from pathlib import Path

DETERMINISTIC = {
    "request_count","successes","errors","requested_bytes","hit_bytes","hits","misses",
    "hit_rate","miss_rate","byte_hit_rate","failure_rate","modeled_backend_reads",
    "db_select_attempts","db_select_ok","modeled_backend_reads_per_1000",
    "db_select_attempts_per_1000","db_select_ok_per_1000","admissions","rejects",
    "admission_rejects_first_touch","admission_rejects_oversized_resident",
    "admission_rejects_oversized_ghost","duplicate_completions","resident_evictions",
    "evicted_bytes","ghost_evictions","ghost_evicted_bytes","resident_bytes","ghost_bytes",
    "peak_logical_bytes","measured_peak_logical_bytes","hot_retention_pre",
    "hot_retention_scan","hot_retention_post","recovery_requests",
}
TIMING = {"latency_p50_ms","latency_p95_ms","latency_p99_ms","throughput_rps"}
CONDITION = ("layer","trace_id","capacity_fraction","scan_fraction","policy")
REQUEST_FIELDS = ("seq","phase","key","size_bytes","is_scan","hit","db_select_attempted","db_select_ok")


def read(path):
    return json.loads(path.read_bytes())


def load_csv(root, file, fields, metrics=None):
    with (root/file).open(encoding="utf8",newline="") as src:
        indexed={}
        for row in csv.DictReader(src):
            if metrics is not None and row["metric"] not in metrics:
                continue
            key=tuple(row[k] for k in fields)
            assert key not in indexed,(file,key)
            indexed[key]=row
    return indexed


def project(row, fields):
    return tuple(row[k] for k in fields)


def equal_tables(left, right, file, keys, values, metrics=None):
    a=load_csv(left,file,keys,metrics)
    b=load_csv(right,file,keys,metrics)
    assert a.keys()==b.keys(),file
    for key in a:
        assert project(a[key],values)==project(b[key],values),(file,key)
    return len(a)


def request_data(root, run):
    with gzip.open(root/run["request_log"],"rt",encoding="utf8") as stream:
        for line in stream:
            yield project(json.loads(line),REQUEST_FIELDS)


def summary(row):
    def n(field):
        return f"{float(row[field]):,.4f}" if row[field] else "—"
    return f"{n('median')} [{n('minimum')}–{n('maximum')}] · IQR {n('iqr')}"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("canonical",type=Path)
    p.add_argument("reproduction",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    a,b=args.canonical,args.reproduction
    x,y=[read(r/"manifests/experiment.json") for r in (a,b)]
    for r,m in ((a,x),(b,y)):
        seal=read(r/"manifests/evaluation.json")
        report=read(r/"verification.json")
        assert report["official_core_pass"] and report["verified_runs"]==380 and report["verification_scope"]=="official"
        assert m["purpose"]=="official" and seal["official_core_pass"]
    assert x["machine_session_id"]!=y["machine_session_id"]
    assert project(x["environment"],("commit","source_sha256","dependency_lock_sha256","python"))==project(y["environment"],("commit","source_sha256","dependency_lock_sha256","python"))
    assert x["plan_sha256"]==y["plan_sha256"] and x["plan"]==y["plan"]
    requests=0
    for e in x["plan"]["runs"]:
        address=f"manifests/run_{e['order']:03d}.json"
        ra,rb=[read(r/address) for r in (a,b)]
        assert ra["summary"]==rb["summary"] and ra["run_id"]==rb["run_id"]==e["run_id"]
        u,v=(read(r/ra["summary"]) for r in (a,b))
        exact=("scenario","budget_bytes","workload_sha256","commit","status")
        assert project(u,exact)==project(v,exact)
        compare=0
        for q1,q2 in zip(request_data(a,u),request_data(b,v),strict=True):
            assert q1==q2,(e["run_id"],compare)
            compare+=1
        assert compare==e["request_count"]
        requests+=compare
        if (e["order"]+1)%40==0:
            print(f"Compared {e['order']+1}/380 runs",flush=True)
    assert requests==21840000
    metrics=equal_tables(a,b,"evaluation/per_run_metrics.csv",(*CONDITION,"repeat","metric"),("value","unit"),DETERMINISTIC)
    windows=equal_tables(a,b,"evaluation/phase_windows.csv",(*CONDITION,"repeat","window_index"),
                         ("hit_rate","control_hit_rate","control_path","recovery_status","end_offset_exclusive"))
    recoveries=equal_tables(a,b,"evaluation/recovery.csv",(*CONDITION,"repeat"),
                           ("recovery_requests","control_path","censor_limit","recovery_censored","status","zero_control_windows","post_window_hit_rate_gaps_pp"))
    pairs=equal_tables(a,b,"evaluation/paired_summary.csv",(*CONDITION,"metric","statistic"),
                       ("median","minimum","maximum","iqr","n","unit"),DETERMINISTIC)
    def host(manifest):
        env=manifest["environment"]
        spec=env["machine"]
        return f"{env['platform']} · {spec['architecture']} · {spec['logical_cpus']} logical CPUs · {spec['ram_bytes']/1024**3:.2f} GiB RAM"

    def timing_label(metric):
        return {"latency_p50_ms":"HTTP p50 (ms)", "latency_p95_ms":"HTTP p95 (ms)",
                "latency_p99_ms":"HTTP p99 (ms)", "throughput_rps":"Throughput (requests/s)"}[metric]

    lines=["# Cross-machine comparison","",
           f"Both official bundles passed their frozen gate and match the release identity {x['environment']['commit']}. "
           f"The plan digest is {x['plan_sha256']}. The comparison joined each condition, policy and repeat within the full matrix.",
           "",f"Thịnh session {x['machine_session_id']}. Hậu session {y['machine_session_id']}.",
           f"Thịnh host {host(x)}.",
           f"Hậu host {host(y)}.",
           "",f"Exact equality across {requests:,} ordered requests and decisions, {metrics:,} deterministic export values, "
           f"{windows:,} control-window rows, {recoveries} recovery rows and {pairs:,} deterministic paired summaries.",
           "", "## DB timings by host","",
           "Values are medians [min–max] and IQR across each host's five repeats. Each host contributes its own timing data. "
           "Host hardware, OS, scheduling, Docker and power management can influence the observed spread. "
           "The two runs do not isolate which environmental factor caused any difference.",
           "", "| Condition, policy and metric | Thịnh | Hậu |","|---|---:|---:|"]
    keys=(*CONDITION,"metric")
    left,right=[load_csv(r,"evaluation/summary.csv",keys,TIMING) for r in (a,b)]
    assert left.keys()==right.keys()
    for key in sorted(left):
        if key[0]=="db":
            policy={"lru_all":"LRU","lru_twohit":"Two-hit"}[key[4]]
            label=f"{float(key[2]):.0%} capacity / {float(key[3]):.0%} scan / {policy} / {timing_label(key[-1])}"
            lines.append(f"| {label} | {summary(left[key])} | {summary(right[key])} |")
    db_p95=[key for key in left if key[0]=="db" and key[-1]=="latency_p95_ms"]
    db_throughput=[key for key in left if key[0]=="db" and key[-1]=="throughput_rps"]
    p95_gap=[float(right[key]["median"])-float(left[key]["median"]) for key in db_p95]
    throughput_gap=[float(right[key]["median"])-float(left[key]["median"]) for key in db_throughput]
    focal=("db","cluster052","0.05","0.25","lru_all","latency_p95_ms")
    assert focal in left
    lines.extend(["", f"Across DB cells, Hậu's median p95 was {min(abs(g) for g in p95_gap):.2f}–{max(abs(g) for g in p95_gap):.2f} ms lower "
                  f"and median throughput was {min(throughput_gap):.1f}–{max(throughput_gap):.1f} requests/s higher. "
                  "The exact cache decisions and PostgreSQL counts therefore reproduce even though timed performance varies by host.",
                  "Thịnh recorded a battery-powered measurement. Hậu's Drive environment report was a draft, so its settings beyond "
                  "the completed experiment manifest are unavailable for causal attribution."])
    lines.extend(["","## DB paired timing differences","",
                  "Each row summarizes two-hit minus LRU within repeat. The units are milliseconds for latency and requests/s for throughput.",
                  "","| Condition and metric | Thịnh | Hậu |","|---|---:|---:|"])
    left,right=[load_csv(r,"evaluation/paired_summary.csv",(*keys,"statistic"),TIMING) for r in (a,b)]
    for key in sorted(left):
        if key[0]=="db" and key[-1]=="delta":
            lines.append(f"| {float(key[3]):.0%} scan / {timing_label(key[-2])} | {summary(left[key])} | {summary(right[key])} |")
    lines.extend(["","Hậu’s independent bundle is accessible in the [submitted Drive folder](https://drive.google.com/drive/folders/1u_9lwWpWwF4ILtnwH_Yg65EhTHJT2_gu)."])
    lines.extend(["","Sources are each bundle's manifests/experiment.json, evaluation/per_run_metrics.csv, evaluation/summary.csv, evaluation/paired_summary.csv, evaluation/recovery.csv and evaluation/phase_windows.csv."])
    args.output.write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":
    main()
