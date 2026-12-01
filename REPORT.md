https://github.com/ltchcmus/seminar-cache-pollution

# Cache Pollution: Does Waiting for a Second Access Reduce Database Reads?

## Abstract

On the tested PostgreSQL trace, waiting for a second access increased database reads. With a 25% scan and the same cache budget, admit-all LRU issued 7,588 SELECTs per 10,000 measured requests. Two-hit issued 7,821. It kept more of its starting hot keys but needed 400 more requests to recover. On a second trace, simulation favored Two-hit. [Official results and claim index][claims]

## Question and related work

> At a fixed cache size, how does two-hit admission change database reads and post-scan recovery compared with admit-all LRU?

Consider a full two-slot cache holding A and B. For requests X, Y, A, B, where X and Y occur only once, admit-all LRU misses four times. Two-hit can leave A and B resident and miss twice. Starting empty with A, A, A reverses the advantage: LRU reads once and Two-hit twice. These examples motivate the experiment. The benchmark charges key markers to the same total budget. [Yang, Yue and Rashmi][twitter-paper] describe diverse access patterns across Twitter’s production caches. [TinyLFU][tinylfu] uses estimated recent frequency to decide admission. [S3-FIFO][s3fifo] uses a small FIFO queue to filter low-reuse objects. Our change applies a simpler rule based on a second miss.

## Method

**Baseline and change.** Admit-all LRU inserts a fitting object after its first miss. Two-hit records a key marker on the first miss and admits the object on the next miss while the marker survives. Both use LRU eviction for resident entries. We held the host, trace order, payload size, request load and total logical byte budget fixed within each pair. Two-hit reserves 10% of that budget for markers, so its resident allocation is smaller. This is part of the admission policy’s cost. [Policy specification][policy]

**Data and load.** We used read-only slices from Twitter’s anonymized cache traces with fixed 1,024-byte payloads. The simulator used the first 60,000 retained reads per trace for cluster017 and cluster052, capacities of 1%, 5% and 10% of the base working set, and scan fractions of 0%, 10%, 25% and 50%. LFU was an additional simulator comparison. PostgreSQL used the first 12,000 cluster052 reads at 5% capacity and 0% or 25% scan. Synthetic one-time keys replaced the specified share of the scan phase. Replay preserved request order, dispatched one request at a time and excluded warmup from measured totals. The controlled change to load was scan replacement. Testing arrival-rate bursts would require timed or concurrent replay. [Pinned data][data] · [Protocol][protocol]

**Environment and metrics.** The canonical attempt ran on a Ryzen 7 PRO 6850U with 14.77 GiB RAM, Windows 11 build 26300, [CPython 3.12.5][python] and [PostgreSQL 16.15][postgres] in Docker. The laptop ran on battery in Balanced mode. Each condition-policy pair had five repeats, yielding 360 simulator runs and 20 PostgreSQL runs. We measured simulated misses and actual SELECT attempts per 1,000 requests separately. HTTP p95 is the client-observed round-trip latency within each run. Recovery is the post-scan request count through the third consecutive window at or above 95% of the same-policy, same-repeat zero-scan control hit rate in the corresponding window. [Host record][host], [execution record][execution] and [protocol][protocol].

## Findings

**PostgreSQL.** The table reports medians across five repeats. Brackets give the observed min–max. Rows without brackets had zero spread within each cell. Claim IDs resolve to per-run and raw paths in the [claim index][claims].

| Metric | Scan | LRU | Two-hit | Claim IDs |
|---|---:|---:|---:|---|
| SELECT attempts per 1,000 requests | 0% | 738.0 | 768.1 | OBS00008, OBS00049 |
| SELECT attempts per 1,000 requests | 25% | 758.8 | 782.1 | OBS00090, OBS00131 |
| HTTP p95, ms | 25% | 6.9606 [6.8425, 7.1854] | 6.9920 [6.8044, 7.4708] | OBS00107, OBS00148 |
| Hot keys retained at end of scan, % | 25% | 54.55 | 84.62 | OBS00105, OBS00146 |
| Recovery, post-scan requests | 0% | 600 | 600 | OBS00034, OBS00075 |
| Recovery, post-scan requests | 25% | 800 | 1,200 | OBS00116, OBS00157 |

Two-hit’s paired read penalty narrowed from **+30.1** to **+23.3 SELECTs per 1,000** as scan replacement rose. The 25% penalty was **+3.07%** and identical across repeats. Of the 233 extra SELECTs per 10,000 requests, the before-, during- and after-scan differences were −4, +11 and +226. This locates the gap without isolating its cause. LRU retained 6 of its 11 pre-cached hot keys and Two-hit retained 11 of its 13. Both policies recovered in all five repeats at 25% scan. The paired p95 median was **−0.0025 ms**, with an observed range of **−0.1776 to +0.4186 ms** and IQR of **0.0695 ms**. The repeats give mixed evidence for a latency advantage. Two-hit reserved **36,047 of 360,473 logical bytes** for markers and ended with 323,487 resident bytes versus 359,538 for LRU. [Paired results, memory and recovery][analysis] · [Claims OBS03145, OBS03309, OBS03311, OBS03377, OBS00161, OBS00120][claims]

**Simulation.** The intervals below span the four scan levels at each capacity. Each cell in the full matrix has five repeats with zero spread. The values are Two-hit minus LRU modeled reads per 1,000 requests.

| Trace | 1% capacity | 5% capacity | 10% capacity |
|---|---:|---:|---:|
| cluster017 | −97.38 to −93.90 | −77.28 to −72.98 | −72.10 to −61.50 |
| cluster052 | +14.46 to +22.96 | +49.36 to +67.62 | +55.66 to +75.20 |

Larger budgets reduced modeled reads at fixed trace and scan for all three simulated policies. At 5% capacity and 25% scan, Two-hit changed modeled reads per 1,000 by −77.28 on cluster017 and +56.24 on cluster052. The direction held in all 12 configurations per trace. Its simulated recovery matched LRU in 15 of 24 conditions and was earlier by 1,000 or 2,000 post-scan requests in the other nine. [Full simulation results and claim IDs][analysis] · [Paired read matrix][numbers]

## Recommendation and limits

Use admit-all LRU in the tested PostgreSQL setting when the priority is fewer database reads. Consider Two-hit when a representative trace shows fewer reads or when preserving hot keys has enough value to justify the cost. This study covers two trace slices, a fixed payload, one database trace and capacity, and serial loopback traffic. The logical byte budget charges memory for markers. Actual process memory also includes allocator and runtime overhead. Variable object sizes and concurrent bursts could change the trade-off. We tested a fixed marker reserve as part of the policy, so separate changes to that reserve need their own comparison.

## Reproduction and sources

Follow the [README setup][readme] for the pinned Python and Docker prerequisites, then run this PowerShell command from a fresh Windows clone.

```powershell
.\reproduce.ps1 -ConfirmOfficial
```

The launcher resolves `seminar-v1.0.0` at `229d327f4a4653891805eb81c3e95fc902a2afc4`. The [canonical results][raw] include raw requests, run receipts and derived metrics. Both bundles passed [official verification][verification]. The [independent comparison][replication] matched all 21,840,000 cache decisions across the two hosts. Timing summaries remain per-host. The [independent data folder][drive] and [recorded seminar][talk] accompany the results.

Primary sources consulted on **29 November 2026**. Yang, Yue and Rashmi, [Twitter cache workload study][twitter-paper], OSDI 2020. Twitter, [production cache traces][twitter-data], CC BY 4.0. Einziger, Friedman and Manes, [TinyLFU][tinylfu]. Yang et al., [FIFO Queues Are All You Need for Cache Eviction][s3fifo], SOSP 2023. [Python 3.12.5 release][python] and [PostgreSQL 16.15 release notes][postgres].

[claims]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/CLAIMS_INDEX.md
[analysis]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F4_SCIENTIFIC_ANALYSIS.md
[numbers]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md#simulation-display-table
[host]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/host.json
[execution]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_EXECUTION_REPORT.md
[verification]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_OFFICIAL_VERIFICATION_REPORT.md
[replication]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/CROSS_MACHINE_COMPARISON.md
[raw]: https://github.com/ltchcmus/seminar-cache-pollution/tree/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/official/thinh/thinh-20261129T053133Z-655d9af6
[readme]: https://github.com/ltchcmus/seminar-cache-pollution/blob/7dd4e4264aa6419657e67f36c453b20b2a261865/README.md#3-reproduce-the-complete-official-study
[policy]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/docs/POLICIES.md
[data]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/docs/DATASET.md
[protocol]: https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/docs/EXPERIMENT_PROTOCOL.md
[twitter-paper]: https://www.usenix.org/conference/osdi20/presentation/yang
[twitter-data]: https://github.com/twitter/cache-trace
[tinylfu]: https://arxiv.org/abs/1512.00727
[s3fifo]: https://pdl.cmu.edu/PDL-FTP/Storage/FIFOqueues-SOSP23_abs.shtml
[python]: https://www.python.org/downloads/release/python-3125/
[postgres]: https://www.postgresql.org/docs/release/16.15/

[drive]: https://drive.google.com/drive/folders/13dNrWpnBQTWEtm7_fdnPy5PfeNmELDg3
[talk]: https://youtu.be/r0oIe2Wf5qY
