# Công → Thịnh: research and presentation handoff

This handoff records the pre-run design and hypotheses. The submitted [report](../REPORT.md) and [talk](../TALK.md) give the final question and measured results.

Submission title: **Cache Pollution: Does Waiting for a Second Access Reduce Database Reads?**

Question: at a fixed total logical cache budget, under unmodified and scan-injected read workloads derived from Twitter cache traces, how does bounded two-hit admission change backend SELECTs per1000 requests versus admit-all LRU, and what are the p95 end-to-end latency, recovery and memory trade-offs? Pollution is not concurrent cache stampede.

Hypotheses, not findings: filtering one-time scans may preserve reused resident objects; the extra miss before admission, smaller resident partition and ghost churn may make Two-hit worse; fewer reads need not improve latency. LFU is a supplementary eviction-policy comparison, not an isolation of admission effects. No empirical claim is justified before official evidence.

## Verified technical mechanism

One shared S1 engine serves simulator and actual HTTP cache-aside service. LRU admits fitting completed misses and evicts oldest resident; Two-hit uses the same resident LRU with bounded key-only ghost. First completed miss stores a marker, second completed miss while marker survives admits payload, only subsequent resident access can hit. Ghost evictions can erase that opportunity. LFU evicts minimum resident frequency, recency tie-break, with no unbounded historical counts. No TTL/write/prefetch/coalescing/future hot-set input.

Twitter CC-BY4.0 pinned commit1c503676d6972d4394a360e09162149a6c00f516, exact two8MiB prefixes, primary cluster052 and secondary017; URLs/byte hashes/transforms in DATASET/WORKLOAD. Chronological eligible GET/GETS order, including inversions, is preserved. Payload is deterministic synthetic1024B, not original production values. Scan is controlled replacement, not a measured Twitter burst. SIM60k and DB12k requests; unchanged warmup/pre/post across fractions; seed20261127; same workload for policies/repeats/capacities within a layer/fraction.

Same total logical B, data, load, source, machine, phases, prewarm and instrumentation. Resident cost=payload+UTF8key+64, ghost=key+32. Two-hit reserves floor(.1B), cannot borrow unused reserve; logical bytes are not RSS. SIM two traces×three capacities×four fractions×three policies×five repeats=360; DB primary/c05/f0,f25/two policies×five=20. Serial HTTP and warm PG/OS caches; do not generalize to production concurrency or arbitrary traces.

## Metrics and evidence

Exclude warmup from measured totals, retain its state. Actual SELECT attempts/successes are real DB observations; SIM backend reads are modeled misses. Per-run successful measured HTTP p50/p95/p99 use nearest rank; then repeat medians/min/max/Type7 IQR, without pooling request latencies across runs. Report actual n, failure rate and paired effects formed within repeat. Reduction=100×(LRU−change)/LRU, undefined at zero baseline; absolute delta=change−LRU. Retain unfavorable/neutral results.

Recovery compares corresponding zero-scan controls:30 windows, SIM1000/DB200 requests, each≥.95control, first three consecutive, count through end of third. No recovery=null+censored at30000/6000; never impute that limit as recovery. Report recovered/censored/unavailable and conditional recovered-only median. Zero-control windows have trivial zero threshold and explicit gaps. Recovery is cache hit-rate recovery, not database failover.

Official aggregate locations will be `results/OFFICIAL_ID/summary.csv`, `evaluation/paired_summary.csv`, `evaluation/recovery_summary.csv`, `figures/`, `claims.csv`, `verification.json`. They are not yet produced. Trace an OBS claim → summary_file/one-based row → source run IDs/raw paths → request/boundary/SQL evidence. Review verification scope/units/n/spread/limits and check raw independently. S6 development examples and S7 pilot are demonstrations, never official headline numbers. Sampled RSS/CPU and DB interior memory peaks have declared verification limits; integrity hashes are not execution attestation.

## Demonstration and media

README/QA_RUNBOOK provide actual local API/DB demo and pilot commands; record real terminal/application output with Hậu after candidate checkout. Explain architecture: trace→verified workloads→simulator and HTTP client→one API worker→shared policy→PostgreSQL→raw→verifier→statistics→figures→claims. Hậu supplies actual official logs/measurement footage; do not synthesize terminal screenshots, charts or teammate voices.

Kit V4 video materials are copied verbatim into [VIDEO_AI_BRIEF](research-kit/v4/VIDEO_AI_BRIEF.md), [VIDEO_SCRIPT](research-kit/v4/VIDEO_SCRIPT.md), [REPORT_RUNBOOK](research-kit/v4/REPORT_RUNBOOK.md). Old Kit references/roadmap do not override current frozen contracts or this repository. Mechanism visuals must say illustration/not measured; no ghost payload or second-miss HIT. AI introduction is optional and does not replace real member presentations.

REPORT.md≤3 pages with public repository URL on its first line; official recorded video≤8min; all three present actual contributions; include actual measurement/log; every report/slide/video/FB number needs raw evidence and claim ID. Check latest Classroom rubric/upload limit, actual roster and submission timing with the members. No final report/slides/video/FB/submission or human signoff is created in S7. Thịnh owns the research interpretation after Hậu's official measurement handoff; Công reviews technical accuracy.
