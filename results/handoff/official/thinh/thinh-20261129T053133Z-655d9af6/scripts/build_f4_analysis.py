"""Render F4 tables and evidence references from the verified canonical attempt."""
from collections import Counter
import csv
import json
from pathlib import Path

WORK = Path(__file__).resolve().parents[1]
ATTEMPT = json.loads((WORK/"attempt.json").read_bytes())
ROOT = Path(ATTEMPT["reserved_output"])
PROOF = WORK/"verification"
POLICIES = ("lru_all", "lru_twohit", "lfu_all")
NAMES = dict(zip(POLICIES, ("LRU", "Two-hit", "LFU"), strict=True))
READS = "modeled_backend_reads_per_1000"
SELECTS = "db_select_attempts_per_1000"


def table(file):
    with (ROOT/file).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def index(source, fields):
    found = {tuple(row[k] for k in fields): row for row in source}
    assert len(found) == len(source), fields
    return found


S = index(table("evaluation/summary.csv"), ("scenario_id","policy","metric"))
P = index(table("evaluation/paired_summary.csv"), ("scenario_id","policy","metric","statistic"))
R = index(table("evaluation/recovery_summary.csv"), ("scenario_id","policy"))
C = index(table("claims.csv"), ("scenario_id","policy","metric"))
PH = index(table("evaluation/phase_metrics.csv"), ("scenario_id","policy","repeat","phase","metric"))


def obs(scenario, policy, metric):
    return C[scenario, policy, metric]["claim_id"]


def point(scenario, policy, metric):
    return float(S[scenario, policy, metric]["median"])


def delta(scenario, policy, metric):
    return float(P[scenario, policy, metric, "delta"]["median"])


def distribution(row, digits=2, multiplier=1):
    def n(key):
        return f"{float(row[key])*multiplier:,.{digits}f}"
    return f"{n('median')} [{n('minimum')}–{n('maximum')}] · IQR {n('iqr')}"


def sim_id(trace, capacity, scan):
    return f"cluster{trace}-sim-c{capacity:02}-s{scan:02}"


def evidence(scenario, policy, metric, digits=2, multiplier=1):
    return distribution(S[scenario,policy,metric],digits,multiplier) + f" ({obs(scenario,policy,metric)})"


def main():
    exits = json.loads((PROOF/"exit.json").read_bytes())["exits"]
    assert len(exits) == 5 and set(exits.values()) == {0}
    assert json.loads((ROOT/"verification.json").read_bytes())["official_core_pass"]
    sim = [sim_id(trace, cap, scan) for trace in ("017","052") for cap in (1,5,10) for scan in (0,10,25,50)]
    db = ["cluster052-db-c05-s00","cluster052-db-c05-s25"]
    assert Counter(round(delta(s,"lru_twohit",READS),8)<0 for s in sim) == {True:12,False:12}
    assert all(delta(s,"lru_twohit",READS)!=0 for s in sim)
    assert delta(db[1],"lru_twohit",SELECTS)>0 and delta(db[0],"lru_twohit",SELECTS)>0
    assert sum(int(row["censored_runs"]) for row in R.values())==0
    for s in sim:
        for p in POLICIES:
            assert float(S[s,p,READS]["spread"]) == 0
    for s in db:
        for p in POLICIES[:2]:
            assert point(s,p,"db_select_ok") == point(s,p,"db_select_attempts")
    lines = ["""# F4 scientific analysis

The canonical PostgreSQL experiment supports **admit-all LRU for cluster052 at 5% capacity** if the objective is fewer database reads. At 25% scan replacement, two-hit issued **23.3 more SELECT attempts per 1,000 requests** (+3.07%) while retaining **30.07 percentage points** more of its own pre-cached hot keys. The simulation shows a trace-dependent result. Two-hit reduced modeled reads in every cluster017 condition and increased them in every cluster052 condition.

Only the official attempt **thinh-20261129T053133Z-655d9af6** contributes to these results. The source is seminar-v1.0.0 at 229d327f4a4653891805eb81c3e95fc902a2afc4. The canonical evidence is under results/official/thinh/thinh-20261129T053133Z-655d9af6. Each observation ID resolves through that bundle's claims.csv to a summary row, five runs, and raw artifacts. F3_OFFICIAL_VERIFICATION_REPORT.md records the full check.

## Design and interpretation

The experiment used 360 simulator runs and 20 PostgreSQL runs. Each condition-policy cell has five repeats on the same host. Policies within a pair see the same workload and total logical byte budget. Scan fraction is the share of the scan phase replaced with unique objects. Warmup establishes state and is excluded from measured totals. Percentiles are calculated per HTTP run before Type 7 summaries. A table entry is median [min–max] · IQR unless otherwise noted. Paired effects are two-hit or LFU minus LRU within the same repeat, then summarized. The count and cache-state ranges collapse to zero spread when the workload and policy are deterministic. The reported timing spread describes observed repeat variability.

## Simulation across all 24 conditions

Values are median modeled reads per 1,000 measured requests. Each value represents five repeats with min = median = max and IQR = 0. Positive deltas mean more reads than LRU.

| Trace | Capacity | Scan | LRU | Two-hit | LFU | Two-hit − LRU | LFU − LRU | Two-hit paired claim |
|---|---:|---:|---:|---:|---:|---:|---:|---|"""]
    for s in sim:
        trace, _, cap, scan = s.split("-")
        values = [point(s,p,READS) for p in POLICIES]
        effects = [delta(s,p,READS) for p in POLICIES[1:]]
        lines.append(f"| {trace} | {int(cap[1:])}% | {int(scan[1:])}% | {values[0]:.2f} | {values[1]:.2f} | {values[2]:.2f} | {effects[0]:+.2f} | {effects[1]:+.2f} | {obs(s,'lru_twohit',READS+':delta')} |")
    lines.append("""
- **Workload dominates the direction.** Two-hit reduced reads by 61.50–97.38 per 1,000 across cluster017 and increased them by 14.46–75.20 across cluster052. None of the 24 paired read-rate medians was zero. LFU, a SIM-only comparison, also improved all 12 cluster017 cells and worsened all 12 cluster052 cells. A positive result on one trace therefore gives weak grounds to change the default for a different trace.
- **Scan sensitivity.** In cluster052 the excess reads for two-hit fell monotonically as scan replacement increased at each budget, while staying above LRU. At 5%, the pair gap shrank from +67.62 to +49.36 reads/1,000 between zero and 50% replacement. In cluster017 the two-hit benefit was already present at zero scan. The 5% effects at 25% and 50% replacement both rounded to −77.28, a plateau in the paired advantage rather than a tie between policies.
- **Capacity sensitivity.** Higher budgets reduced reads at fixed trace and scan for all three policies in this grid. In cluster017, the two-hit advantage over LRU was smaller at 10% than at 1% for each scan setting. In cluster052, the penalty was greater at 10% than at 1% at each scan setting. Budget changes affect both the resident bytes and the size of two-hit's ghost reserve.
- **Hit and miss rates.** Fixed 1,024-byte objects make byte-hit rate equal to request hit rate in these runs. The modeled read rate equals 1,000 times the miss fraction, so each row's lower read policy has the correspondingly higher hit rate. Across the grid, LRU's median hit rate ranged from 13.12% to 46.64%, two-hit from 18.15% to 52.79%, and LFU from 13.14% to 53.65%. See all per-condition values and claim IDs in evaluation/summary.csv and claims.csv.
- **Retention, recovery and throughput.** Relative to LRU, two-hit had greater end-scan retention in 16 SIM cells, lower retention in five and equal retention in three. The retention denominator is each run's own pre-cached hot subset. LFU retained at least as many of its pre-cached hot keys proportionally as LRU in every SIM cell. Two-hit and LFU each reached the three-window recovery rule earlier than LRU in nine cells and tied LRU in 15. The 3,000-request threshold is the earliest possible SIM declaration. SIM throughput covers the local replay and its instrumentation. Median rates across conditions ranged from 11,120 to 11,865 requests/s for LRU, 11,140 to 11,918 for two-hit, and 10,789 to 11,757 for LFU. Two-hit's paired throughput median was lower in 20 of 24 cells. SIM HTTP metrics are unavailable.

## PostgreSQL outcomes

The rows below cover the four DB condition-policy cells, each with five repeats. Attempt and success counters agreed for each measured run. The scan comparison replaces unique requests only during the scan phase. Times use actual client-observed HTTP round trips.""")
    labels = [("hit_rate","Hit rate (%)",2,100),("miss_rate","Miss rate (%)",2,100),
              ("db_select_attempts","Actual SELECT attempts",0,1),
              (SELECTS,"SELECT attempts per 1,000",1,1),
              ("latency_p50_ms","HTTP p50 (ms)",4,1),("latency_p95_ms","HTTP p95 (ms)",4,1),
              ("latency_p99_ms","HTTP p99 (ms)",4,1),("throughput_rps","Throughput (requests/s)",2,1),
              ("resident_bytes","Closing resident bytes",0,1),("ghost_bytes","Closing ghost bytes",0,1),
              ("measured_peak_logical_bytes","Measured peak logical bytes",0,1),
              ("hot_retention_scan","End-scan hot retention (%)",2,100),
              ("hot_retention_post","End-post hot retention (%)",2,100),
              ("recovery_requests","Recovery length (post requests)",0,1)]
    lines.extend(["| Metric | 0% LRU | 0% Two-hit | 25% LRU | 25% Two-hit |","|---|---:|---:|---:|---:|"])
    for m,label,digits,mult in labels:
        cells = [evidence(s,p,m,digits,mult) for s in db for p in POLICIES[:2]]
        lines.append("| " + " | ".join([label,*cells]) +" |")
    lines.extend(["","### Matched policy effects","","| Metric and unit | Zero scan Δ | 25% scan Δ |","|---|---:|---:|"])
    for metric, label, stat, digits in [(SELECTS,"SELECTs per 1,000","delta",1),
                                      (SELECTS,"SELECTs relative (%)","relative_change_pct",2),
                                      ("latency_p95_ms","HTTP p95 (ms)","delta",4),
                                      ("throughput_rps","Throughput (requests/s)","delta",2),
                                      ("hot_retention_scan","Hot retention (percentage points)","percentage_points",2),
                                      ("recovery_requests","Recovery length (post requests)","delta",0)]:
        cells = [distribution(P[s,"lru_twohit",metric,stat],digits)+f" ({obs(s,'lru_twohit',metric+':'+stat)})" for s in db]
        lines.append("| "+ " | ".join([label,*cells])+" |")
    lines.extend(["","### Scan cost by phase","","| Policy | Phase | 0% SELECTs | 25% SELECTs | Added SELECTs |","|---|---|---:|---:|---:|"])
    for p in POLICIES[:2]:
        for ph in ("pre","scan","post"):
            values = [[int(PH[s,p,str(k),ph,"db_select_attempts"]["value"]) for k in range(1,6)] for s in db]
            assert all(len(set(v))==1 for v in values)
            a,b = [v[0] for v in values]
            lines.append(f"| {NAMES[p]} | {ph} | {a:,} | {b:,} | {b-a:+,} |")
    lines.append("""
The phase table uses evaluation/phase_metrics.csv for repeats 1–5 in the two DB scenario IDs above. Scan injection added 208 SELECTs per LRU run and 140 per two-hit run across the measured phases. A smaller increase from its own baseline still left two-hit with 233 more SELECTs than LRU at 25% scan. During the scan phase alone the gap was 11 queries, and 226 extra post-phase queries account for most of the remaining end-to-end gap. This separates immediate pollution sensitivity from total service cost.

### Reading the trade-offs

- **Timing is inconclusive for a latency win.** The 25% paired p95 median delta is approximately zero and its repeat range spans both signs. Relative p95 change at that scan level had median roughly −0.04%. Paired throughput medians favored LRU at both scan levels, with repeat ranges spanning zero. A median paired delta and the difference of marginal medians are different calculations. Timing is specific to this host and serial loopback configuration.
- **The ghost reserve exchanges resident capacity for admission history.** At a total DB budget of 360,473 logical bytes, two-hit reserved 36,047 bytes for ghost keys. Its closing resident state used 323,487 bytes while the ghost list used 36,009. LRU used 359,538 resident bytes with no ghost state. The two-hit first-touch rejection count at 25% scan was 6,678 measured misses (OBS00124). Filtering one-time objects explains part of the retention pattern, and the reduced resident capacity and two-miss admission rule can also cost hits. This experiment compares the complete policies at equal total modeled bytes. It contains no separate ghost-size ablation.
- **Recovery and retention measure different properties.** Both policies at 25% scan eventually recovered in all five repeats. Two-hit retained more of its own starting hot subset at the scan boundary, but reached the three-window threshold four hundred post requests later under its own matched zero-scan control. Retention denominators differ by policy, so the fractional gain should be presented as a policy-specific retention comparison.
- **Neutral outcomes.** At zero scan, each DB policy reaches the first possible 600-request recovery declaration against its control. Across both layers all 380 runs recovered without censoring or unavailable controls. No censor-limit imputation enters these medians. At the 25% DB cell the latency evidence remains mixed.

## SIM and actual PostgreSQL

The corresponding cluster052 simulator and DB conditions agree on the direction of the paired backend-read effect. At 5% capacity and 25% scan the full SIM workload has +56.24 modeled reads per 1,000 for two-hit (OBS09533 may be located by the matching scenario and metric in the claims index). The PostgreSQL workload has +23.30 actual SELECTs per 1,000 (OBS03309). Slice length, absolute byte budget and measurement boundary differ between the official SIM and DB matrices. For the identical 12,000-request DB slices, the independent policy oracle matched every decision in every DB run, and PostgreSQL statement deltas agreed with recorded successful misses. This is the direct behavioral comparison. SIM wall time cannot establish HTTP latency or throughput.

## Practical conclusion

Use two-hit when a representative trace shows that retaining reused objects produces a repeatable benefit in the primary service metric at the intended total budget. Cluster017 provides examples of reduced modeled reads, including under strong scan injection, warranting separate DB validation before deployment. Prefer LRU for the measured cluster052 DB condition when database load is the priority. Consider two-hit on that workload only if retention has separate operational value worth the observed extra reads, with the slower measured recovery documented.

The two trace prefixes, frozen fixed-size logical budget, serial arrivals, seeded content and one host limit generalization. There are no measurements of concurrent production traffic, user-facing network latency or physical RAM savings from the logical budget. The independent Hậu reproduction belongs to Task 6 and contributes no repeats to these canonical distributions.
""")
    # Resolve the SIM-to-DB comparison reference from the canonical claim index.
    lines[-1] = lines[-1].replace("OBS09533 may be located by the matching scenario and metric in the claims index",
                                    obs(sim_id("052",5,25),"lru_twohit",READS+":delta"))
    (WORK/"F4_SCIENTIFIC_ANALYSIS.md").write_text("\n".join(lines).strip()+"\n",encoding="utf8",newline="\n")


if __name__ == "__main__":
    main()
