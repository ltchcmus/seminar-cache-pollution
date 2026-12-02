# F4 scientific analysis

The canonical PostgreSQL experiment supports **admit-all LRU for cluster052 at 5% capacity** if the objective is fewer database reads. At 25% scan replacement, two-hit issued **23.3 more SELECT attempts per 1,000 requests** (+3.07%) while retaining **30.07 percentage points** more of its own pre-cached hot keys. The simulation shows a trace-dependent result. Two-hit reduced modeled reads in every cluster017 condition and increased them in every cluster052 condition.

Only the official attempt **thinh-20261129T053133Z-655d9af6** contributes to these results. The source is seminar-v1.0.0 at 229d327f4a4653891805eb81c3e95fc902a2afc4. The canonical evidence is under results/official/thinh/thinh-20261129T053133Z-655d9af6. Each observation ID resolves through that bundle's claims.csv to a summary row, five runs, and raw artifacts. F3_OFFICIAL_VERIFICATION_REPORT.md records the full check.

## Design and interpretation

The experiment used 360 simulator runs and 20 PostgreSQL runs. Each condition-policy cell has five repeats on the same host. Policies within a pair see the same workload and total logical byte budget. Scan fraction is the share of the scan phase replaced with unique objects. Warmup establishes state and is excluded from measured totals. Percentiles are calculated per HTTP run before Type 7 summaries. A table entry is median [min–max] · IQR unless otherwise noted. Paired effects are two-hit or LFU minus LRU within the same repeat, then summarized. The count and cache-state ranges collapse to zero spread when the workload and policy are deterministic. The reported timing spread describes observed repeat variability.

## Simulation across all 24 conditions

Values are median modeled reads per 1,000 measured requests. Each value represents five repeats with min = median = max and IQR = 0. Positive deltas mean more reads than LRU.

| Trace | Capacity | Scan | LRU | Two-hit | LFU | Two-hit − LRU | LFU − LRU | Two-hit paired claim |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| cluster017 | 1% | 0% | 845.86 | 749.12 | 745.82 | -96.74 | -100.04 | OBS03729 |
| cluster017 | 1% | 10% | 851.48 | 754.10 | 751.46 | -97.38 | -100.02 | OBS04057 |
| cluster017 | 1% | 25% | 859.14 | 762.00 | 760.32 | -97.14 | -98.82 | OBS04385 |
| cluster017 | 1% | 50% | 868.84 | 774.94 | 775.08 | -93.90 | -93.76 | OBS04713 |
| cluster017 | 5% | 0% | 636.48 | 563.50 | 561.68 | -72.98 | -74.80 | OBS05041 |
| cluster017 | 5% | 10% | 647.24 | 571.72 | 570.60 | -75.52 | -76.64 | OBS05369 |
| cluster017 | 5% | 25% | 662.80 | 585.52 | 585.66 | -77.28 | -77.14 | OBS05697 |
| cluster017 | 5% | 50% | 685.18 | 607.90 | 608.98 | -77.28 | -76.20 | OBS06025 |
| cluster017 | 10% | 0% | 533.62 | 472.12 | 463.54 | -61.50 | -70.08 | OBS06353 |
| cluster017 | 10% | 10% | 546.94 | 480.80 | 475.06 | -66.14 | -71.88 | OBS06681 |
| cluster017 | 10% | 25% | 566.22 | 496.66 | 492.18 | -69.56 | -74.04 | OBS07009 |
| cluster017 | 10% | 50% | 595.00 | 522.90 | 519.68 | -72.10 | -75.32 | OBS07337 |
| cluster052 | 1% | 0% | 771.06 | 794.02 | 852.34 | +22.96 | +81.28 | OBS07665 |
| cluster052 | 1% | 10% | 779.30 | 799.44 | 856.20 | +20.14 | +76.90 | OBS07993 |
| cluster052 | 1% | 25% | 788.50 | 806.34 | 861.40 | +17.84 | +72.90 | OBS08321 |
| cluster052 | 1% | 50% | 804.08 | 818.54 | 868.64 | +14.46 | +64.56 | OBS08649 |
| cluster052 | 5% | 0% | 613.92 | 681.54 | 751.18 | +67.62 | +137.26 | OBS08977 |
| cluster052 | 5% | 10% | 626.24 | 689.14 | 757.26 | +62.90 | +131.02 | OBS09305 |
| cluster052 | 5% | 25% | 641.90 | 698.14 | 765.52 | +56.24 | +123.62 | OBS09633 |
| cluster052 | 5% | 50% | 666.80 | 716.16 | 778.98 | +49.36 | +112.18 | OBS09961 |
| cluster052 | 10% | 0% | 552.84 | 628.04 | 672.32 | +75.20 | +119.48 | OBS10289 |
| cluster052 | 10% | 10% | 566.58 | 636.50 | 679.32 | +69.92 | +112.74 | OBS10617 |
| cluster052 | 10% | 25% | 584.24 | 648.00 | 688.44 | +63.76 | +104.20 | OBS10945 |
| cluster052 | 10% | 50% | 613.54 | 669.20 | 704.46 | +55.66 | +90.92 | OBS11273 |

- **Workload dominates the direction.** Two-hit reduced reads by 61.50–97.38 per 1,000 across cluster017 and increased them by 14.46–75.20 across cluster052. None of the 24 paired read-rate medians was zero. LFU, a SIM-only comparison, also improved all 12 cluster017 cells and worsened all 12 cluster052 cells. A positive result on one trace therefore gives weak grounds to change the default for a different trace.
- **Scan sensitivity.** In cluster052 the excess reads for two-hit fell monotonically as scan replacement increased at each budget, while staying above LRU. At 5%, the pair gap shrank from +67.62 to +49.36 reads/1,000 between zero and 50% replacement. In cluster017 the two-hit benefit was already present at zero scan. The 5% effects at 25% and 50% replacement both rounded to −77.28, a plateau in the paired advantage rather than a tie between policies.
- **Capacity sensitivity.** Higher budgets reduced reads at fixed trace and scan for all three policies in this grid. In cluster017, the two-hit advantage over LRU was smaller at 10% than at 1% for each scan setting. In cluster052, the penalty was greater at 10% than at 1% at each scan setting. Budget changes affect both the resident bytes and the size of two-hit's ghost reserve.
- **Hit and miss rates.** Fixed 1,024-byte objects make byte-hit rate equal to request hit rate in these runs. The modeled read rate equals 1,000 times the miss fraction, so each row's lower read policy has the correspondingly higher hit rate. Across the grid, LRU's median hit rate ranged from 13.12% to 46.64%, two-hit from 18.15% to 52.79%, and LFU from 13.14% to 53.65%. See all per-condition values and claim IDs in evaluation/summary.csv and claims.csv.
- **Retention, recovery and throughput.** Relative to LRU, two-hit had greater end-scan retention in 16 SIM cells, lower retention in five and equal retention in three. The retention denominator is each run's own pre-cached hot subset. LFU retained at least as many of its pre-cached hot keys proportionally as LRU in every SIM cell. Two-hit and LFU each reached the three-window recovery rule earlier than LRU in nine cells and tied LRU in 15. The 3,000-request threshold is the earliest possible SIM declaration. SIM throughput covers the local replay and its instrumentation. Median rates across conditions ranged from 11,120 to 11,865 requests/s for LRU, 11,140 to 11,918 for two-hit, and 10,789 to 11,757 for LFU. Two-hit's paired throughput median was lower in 20 of 24 cells. SIM HTTP metrics are unavailable.

## PostgreSQL outcomes

The rows below cover the four DB condition-policy cells, each with five repeats. Attempt and success counters agreed for each measured run. The scan comparison replaces unique requests only during the scan phase. Times use actual client-observed HTTP round trips.
| Metric | 0% LRU | 0% Two-hit | 25% LRU | 25% Two-hit |
|---|---:|---:|---:|---:|
| Hit rate (%) | 26.20 [26.20–26.20] · IQR 0.00 (OBS00019) | 23.19 [23.19–23.19] · IQR 0.00 (OBS00060) | 24.12 [24.12–24.12] · IQR 0.00 (OBS00101) | 21.79 [21.79–21.79] · IQR 0.00 (OBS00142) |
| Miss rate (%) | 73.80 [73.80–73.80] · IQR 0.00 (OBS00028) | 76.81 [76.81–76.81] · IQR 0.00 (OBS00069) | 75.88 [75.88–75.88] · IQR 0.00 (OBS00110) | 78.21 [78.21–78.21] · IQR 0.00 (OBS00151) |
| Actual SELECT attempts | 7,380 [7,380–7,380] · IQR 0 (OBS00007) | 7,681 [7,681–7,681] · IQR 0 (OBS00048) | 7,588 [7,588–7,588] · IQR 0 (OBS00089) | 7,821 [7,821–7,821] · IQR 0 (OBS00130) |
| SELECT attempts per 1,000 | 738.0 [738.0–738.0] · IQR 0.0 (OBS00008) | 768.1 [768.1–768.1] · IQR 0.0 (OBS00049) | 758.8 [758.8–758.8] · IQR 0.0 (OBS00090) | 782.1 [782.1–782.1] · IQR 0.0 (OBS00131) |
| HTTP p50 (ms) | 5.3105 [5.2920–5.5714] · IQR 0.2563 (OBS00024) | 5.4427 [5.3361–5.5245] · IQR 0.1304 (OBS00065) | 5.3091 [5.2825–5.5363] · IQR 0.0283 (OBS00106) | 5.3568 [5.2920–5.5284] · IQR 0.0373 (OBS00147) |
| HTTP p95 (ms) | 6.9920 [6.7013–7.0385] · IQR 0.1578 (OBS00025) | 7.0567 [6.8065–7.3825] · IQR 0.1983 (OBS00066) | 6.9606 [6.8425–7.1854] · IQR 0.1994 (OBS00107) | 6.9920 [6.8044–7.4708] · IQR 0.1575 (OBS00148) |
| HTTP p99 (ms) | 8.6624 [8.5342–8.8620] · IQR 0.0088 (OBS00026) | 8.8812 [8.6111–9.4025] · IQR 0.4830 (OBS00067) | 8.7484 [8.4173–8.8623] · IQR 0.3398 (OBS00108) | 8.8760 [8.6779–9.2647] · IQR 0.2670 (OBS00149) |
| Throughput (requests/s) | 187.65 [181.95–190.39] · IQR 8.05 (OBS00041) | 182.68 [179.89–187.00] · IQR 3.13 (OBS00082) | 186.78 [182.19–189.73] · IQR 3.64 (OBS00123) | 184.96 [180.98–187.93] · IQR 5.67 (OBS00164) |
| Closing resident bytes | 359,538 [359,538–359,538] · IQR 0 (OBS00038) | 323,487 [323,487–323,487] · IQR 0 (OBS00079) | 359,538 [359,538–359,538] · IQR 0 (OBS00120) | 323,487 [323,487–323,487] · IQR 0 (OBS00161) |
| Closing ghost bytes | 0 [0–0] · IQR 0 (OBS00015) | 36,009 [36,009–36,009] · IQR 0 (OBS00056) | 0 [0–0] · IQR 0 (OBS00097) | 36,009 [36,009–36,009] · IQR 0 (OBS00138) |
| Measured peak logical bytes | 360,473 [360,473–360,473] · IQR 0 (OBS00027) | 359,706 [359,706–359,706] · IQR 0 (OBS00068) | 360,473 [360,473–360,473] · IQR 0 (OBS00109) | 359,718 [359,718–359,718] · IQR 0 (OBS00150) |
| End-scan hot retention (%) | 63.64 [63.64–63.64] · IQR 0.00 (OBS00023) | 69.23 [69.23–69.23] · IQR 0.00 (OBS00064) | 54.55 [54.55–54.55] · IQR 0.00 (OBS00105) | 84.62 [84.62–84.62] · IQR 0.00 (OBS00146) |
| End-post hot retention (%) | 63.64 [63.64–63.64] · IQR 0.00 (OBS00021) | 69.23 [69.23–69.23] · IQR 0.00 (OBS00062) | 63.64 [63.64–63.64] · IQR 0.00 (OBS00103) | 69.23 [69.23–69.23] · IQR 0.00 (OBS00144) |
| Recovery length (post requests) | 600 [600–600] · IQR 0 (OBS00034) | 600 [600–600] · IQR 0 (OBS00075) | 800 [800–800] · IQR 0 (OBS00116) | 1,200 [1,200–1,200] · IQR 0 (OBS00157) |

### Matched policy effects

| Metric and unit | Zero scan Δ | 25% scan Δ |
|---|---:|---:|
| SELECTs per 1,000 | 30.1 [30.1–30.1] · IQR 0.0 (OBS03145) | 23.3 [23.3–23.3] · IQR 0.0 (OBS03309) |
| SELECTs relative (%) | 4.08 [4.08–4.08] · IQR 0.00 (OBS03147) | 3.07 [3.07–3.07] · IQR 0.00 (OBS03311) |
| HTTP p95 (ms) | 0.0806 [-0.1855–0.6812] · IQR 0.1029 (OBS03213) | -0.0025 [-0.1776–0.4186] · IQR 0.0695 (OBS03377) |
| Throughput (requests/s) | -6.50 [-10.41–4.75] · IQR 10.05 (OBS03277) | -2.97 [-5.69–2.77] · IQR 3.31 (OBS03441) |
| Hot retention (percentage points) | 5.59 [5.59–5.59] · IQR 0.00 (OBS03206) | 30.07 [30.07–30.07] · IQR 0.00 (OBS03370) |
| Recovery length (post requests) | 0 [0–0] · IQR 0 (OBS03249) | 400 [400–400] · IQR 0 (OBS03413) |

### Scan cost by phase

| Policy | Phase | 0% SELECTs | 25% SELECTs | Added SELECTs |
|---|---|---:|---:|---:|
| LRU | pre | 1,400 | 1,400 | +0 |
| LRU | scan | 1,420 | 1,623 | +203 |
| LRU | post | 4,560 | 4,565 | +5 |
| Two-hit | pre | 1,396 | 1,396 | +0 |
| Two-hit | scan | 1,500 | 1,634 | +134 |
| Two-hit | post | 4,785 | 4,791 | +6 |

The phase table uses evaluation/phase_metrics.csv for repeats 1–5 in the two DB scenario IDs above. Scan injection added 208 SELECTs per LRU run and 140 per two-hit run across the measured phases. A smaller increase from its own baseline still left two-hit with 233 more SELECTs than LRU at 25% scan. During the scan phase alone the gap was 11 queries, and 226 extra post-phase queries account for most of the remaining end-to-end gap. This separates immediate pollution sensitivity from total service cost.

### Reading the trade-offs

- **Timing is inconclusive for a latency win.** The 25% paired p95 median delta is approximately zero and its repeat range spans both signs. Relative p95 change at that scan level had median roughly −0.04%. Paired throughput medians favored LRU at both scan levels, with repeat ranges spanning zero. A median paired delta and the difference of marginal medians are different calculations. Timing is specific to this host and serial loopback configuration.
- **The ghost reserve exchanges resident capacity for admission history.** At a total DB budget of 360,473 logical bytes, two-hit reserved 36,047 bytes for ghost keys. Its closing resident state used 323,487 bytes while the ghost list used 36,009. LRU used 359,538 resident bytes with no ghost state. The two-hit first-touch rejection count at 25% scan was 6,678 measured misses (OBS00124). Filtering one-time objects explains part of the retention pattern, and the reduced resident capacity and two-miss admission rule can also cost hits. This experiment compares the complete policies at equal total modeled bytes. It contains no separate ghost-size ablation.
- **Recovery and retention measure different properties.** Both policies at 25% scan eventually recovered in all five repeats. Two-hit retained more of its own starting hot subset at the scan boundary, but reached the three-window threshold four hundred post requests later under its own matched zero-scan control. Retention denominators differ by policy, so the fractional gain should be presented as a policy-specific retention comparison.
- **Neutral outcomes.** At zero scan, each DB policy reaches the first possible 600-request recovery declaration against its control. Across both layers all 380 runs recovered without censoring or unavailable controls. No censor-limit imputation enters these medians. At the 25% DB cell the latency evidence remains mixed.

## SIM and actual PostgreSQL

The corresponding cluster052 simulator and DB conditions agree on the direction of the paired backend-read effect. At 5% capacity and 25% scan the full SIM workload has +56.24 modeled reads per 1,000 for two-hit (OBS09633). The PostgreSQL workload has +23.30 actual SELECTs per 1,000 (OBS03309). Slice length, absolute byte budget and measurement boundary differ between the official SIM and DB matrices. For the identical 12,000-request DB slices, the independent policy oracle matched every decision in every DB run, and PostgreSQL statement deltas agreed with recorded successful misses. This is the direct behavioral comparison. SIM wall time cannot establish HTTP latency or throughput.

## Practical conclusion

Use two-hit when a representative trace shows that retaining reused objects produces a repeatable benefit in the primary service metric at the intended total budget. Cluster017 provides examples of reduced modeled reads, including under strong scan injection, warranting separate DB validation before deployment. Prefer LRU for the measured cluster052 DB condition when database load is the priority. Consider two-hit on that workload only if retention has separate operational value worth the observed extra reads, with the slower measured recovery documented.

The two trace prefixes, frozen fixed-size logical budget, serial arrivals, seeded content and one host limit generalization. There are no measurements of concurrent production traffic, user-facing network latency or physical RAM savings from the logical budget. The independent Hậu reproduction belongs to Task 6 and contributes no repeats to these canonical distributions.
