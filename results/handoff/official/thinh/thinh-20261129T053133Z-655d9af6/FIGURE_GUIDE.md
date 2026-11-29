# Figure guide

All three focused charts are available in PNG and SVG under seminar-figures. Their exact observation IDs are in seminar-figures/source_claims.json. Values come from the verified canonical evaluation/summary.csv and evaluation/paired_summary.csv. The official bundle retains the sealed original plots and source mapping.

| Figure | How to read | Suggested narration |
|---|---|---|
| [DB reads](seminar-figures/db_selects.svg) | X shows two scan conditions. Y is actual SELECT attempts per 1,000 measured requests. The dot plot uses a focused, labeled y-axis. Each point is a five-repeat median with zero spread. | The orange point is higher in both conditions. Compare policies within a scan condition before discussing two-hit's smaller scan-induced increase. |
| [SIM paired grid](seminar-figures/sim_reads_by_trace.svg) | Cells show the paired difference of modeled reads per 1,000. Blue and minus favor two-hit. Red and plus favor LRU. Both panels share a scale centered at zero. Rows vary total capacity and columns vary scan fraction. | The direction changes with the trace throughout the grid. Name the simulation layer. |
| [DB retention and recovery](seminar-figures/db_retention_recovery.svg) | Left shows the percentage of each policy's own pre-cached hot keys remaining at the end of scan. Right shows post-scan requests until recovery. Both policies recovered in all five repeats. | Higher retention and later recovery occurred together. Cite SELECT counts separately when discussing the backend cost. |

### Optional timing slide

Use the p95 paired-effect row from PRESENTATION_NUMBERS.md with the official figures/db_http_latency.svg. The original shows per-run HTTP latency percentile medians and min–max ranges across repeats. Report the paired difference of −0.0025 ms with its range across zero at 25% scan (OBS03377).
