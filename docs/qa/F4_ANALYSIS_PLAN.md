# F4 analysis plan

Thịnh owns F4 analysis of his predesignated canonical F3 bundle. Apply the [cross-machine plan](CROSS_MACHINE_COMPARISON_PLAN.md) to Hậu's separate reproduction. Start from the successful F3 root and the exact frozen tag. Run raw, completed and official verification as documented in the [benchmark runbook](OFFICIAL_BENCHMARK_RUNBOOK.md). Record command exits and verify that execution and evaluation receipts cover all 380 runs, all five repeats and the same source, plan, workloads and machine session. Preserve the original bundle.

| Evidence | Path in the successful root |
| --- | --- |
| Release source, machine, immutable plan and per-run receipts | `manifests/experiment.json`, `manifests/run_*.json`, `manifests/execution.json` |
| Request-level evidence, outcomes and summaries | `raw/<layer>/<scenario>/<policy>/run_<repeat>.json` and its sibling bundle with compressed requests, auxiliary logs, snapshots, SQL evidence and storage inventory |
| HIT/MISS, modeled reads, actual SQL, HTTP p50/p95/p99, throughput, memory peaks and hot-set retention | `evaluation/per_run_metrics.csv`, `evaluation/phase_metrics.csv`, per-run raw logs and summaries |
| Recovery windows, matched controls and censoring | `evaluation/phase_windows.csv`, `evaluation/recovery.csv`, `evaluation/recovery_summary.csv` |
| Repeat medians and spread, paired effects | `evaluation/summary.csv`, `evaluation/paired_comparisons.csv`, `evaluation/paired_summary.csv` |
| Claims and figures | `claims.csv`, `figures/plot_data.json`, PNG/SVG and `manifests/evaluation.json` |

For the independent audit, derive condition coverage from the frozen Cartesian matrix and stream the recorded workloads and request logs. Reuse the maintained independent reference policy in `tests/independent_science/reference.py` for hit/miss and memory comparisons. The existing pilot-specific test harness has a narrower expected matrix. For the full audit, drive the oracle from the core run manifests. Recompute actual DB reads from SQL evidence and distinguish these from modeled reads. Independently recompute HTTP percentiles, throughput, per-repeat recovery against its matched zero-scan control, censoring, medians and IQR, and paired effects before pooling. Trace every reported claim to its tables and raw evidence, then check plotting units and missing values. Record the comparison procedures and their coverage.

Regenerate tables, claims and figures into a separate ignored root from a verified copy of raw and execution manifests, excluding the evaluation receipt. Run `python -m measure aggregate --results NEW_ROOT --profile core` and verify the regenerated root. Keep original measurement and evaluator identity distinct in the evidence. Retain all directions of effect and use only verified official data for scientific conclusions.
