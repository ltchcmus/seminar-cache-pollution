
# F2.5 visualization audit

F2.5 adds a read-only layer for development, pilot and future official result bundles. The dashboard uses it under **Research charts → Supplementary visualizations**. The existing aggregate tables, figures, claims, receipts and measurement program remain authoritative.

## Evidence inspected

| Bundle | Layers | Original figures | Mapped rows checked |
| --- | --- | ---: | ---: |
| S6 DB parity, results/development/s6-db-parity | DB | 10 | 182 |
| S7 RC1, results/pilot/s7-rc1 | SIM, DB | 20 | 364 |
| F1.5 final pilot, data/s7-development/f15/final-pilot | SIM, DB | 20 | 364 |
| S6 paired development, data/s6-development/paired-sim-01 | SIM, five repeats | 10 | 662 |
| Total | | 60 | 1,572 |

The original audit compared each mapped row against an independently selected source row from the original CSV export, including multiplicity, figure coverage and policy/condition identity. I inspected contact sheets of all 60 rendered PNGs and captured the prior and updated dashboard on pilot evidence. The modern pilot passed the existing completed verifier. For legacy bundles, the supplementary reader checked raw records and recomputed its five input tables. For legacy recovery summaries and paired summaries, it compared all displayed fields and used the freshly rebuilt raw paths. The existing completed verifier requires a current receipt format.

## Confirmed visualization defects

- **Capacity axes imply a sweep that the evidence does not contain.** All inspected DB capacity panels place both policies at 5%, surrounded by empty auto-scaled ticks around that budget. The inspected SIM pilot also has a single capacity. The supplementary view compares policies across measured scans whenever only one budget exists.
- **Unavailable measurements have numerical axes.** SIM SELECT and HTTP panels and DB modeled-read panels display default numerical ticks despite having no observations. The supplementary metric selector offers metrics with at least one valid observation in the chosen layer and trace. Remaining unavailable points and cells stay blank.
- **The original dashboard chart can truncate a slice at 300 rows.** It remains available as a labeled preview and links to the source tables. The supplementary chart builds its complete selection from the bundle and supplies a separate plotted-values table.

The audit found no mismatch between original mapped numerical inputs and their source table rows in the four inspected bundles. The fixed display problems do not require replacing the frozen figures.

## Original figure coverage and new views

| Original figure | Supplementary view and source | Interpretation |
| --- | --- | --- |
| Hit rate | Policy comparison, summary.csv | Compare policy medians at a fixed trace and budget. Fraction values display as percentages on the chart. |
| Modeled backend reads | SIM policy comparison, summary.csv | Select modeled reads per 1,000 requests. |
| Actual PostgreSQL SELECTs | DB policy comparison, summary.csv | Select actual SELECT attempts per 1,000 requests. Successful queries are a distinct metric. |
| Capacity sensitivity | Capacity line, capacity × scan heatmap, summary.csv | Use numeric capacity spacing with gaps for missing observations. A single budget gets grouped bars. Heatmap cells show median and valid repeat count; blank cells have no measurement. |
| Hot-set retention | Policy comparison or heatmap, summary.csv | Select the pre, scan or post metric independently to see which boundary is being compared. |
| Matched-control recovery | Window lines and outcome, phase_windows.csv and recovery.csv | Select a policy and repeat. Dashed control is the same-policy zero-scan repeat. The dotted threshold is control hit rate × the recorded recovery factor. An observed marker and censoring limit have distinct labels. |
| HTTP latency | DB policy comparison and repeat distribution, summary.csv and per_run_metrics.csv | The selected p50, p95 or p99 is calculated for each run. The summary describes the distribution of those run-level percentiles. |
| Logical memory and ghost overhead | Policy comparison and repeat distribution, summary.csv and per_run_metrics.csv | Select resident, ghost, reported peak or measured peak separately where available. Each series keeps its recorded scope and bytes. |
| Paired changes | Paired policy effects, paired_summary.csv plus summary.csv | Absolute delta, percentage points for rates, relative percentage and relative reduction show the median of repeat-level pairs against LRU. Baseline and proposal medians appear separately in the plotted-values table. An undefined relative effect remains blank. |
| Reads versus retention | Hot retention and backend reads, summary.csv | Each scatter point combines two same-condition medians. Use the source table for the repeat count of each coordinate. |

Grouped and line whiskers show Q1–Q3 with at least two valid repeats. The repeat distribution uses a Q1–Q3 box, median line, min–max whiskers and per-repeat points. A one-repeat pilot shows only the observed point. Censored or unavailable recovery is excluded from the conditional recovered-only distribution and remains visible in the individual recovery outcome. These are descriptive plots. Each bundle is analyzed separately, including future results from separate machines.

## Regenerate from an existing result bundle

Use the project's existing locked Python environment. Substitute your actual bundle root and a new output directory outside it. The command reads existing evidence and runs its applicable verification before rendering.

~~~powershell
.\.venv\Scripts\python.exe -m visualization --bundle .\path\to\verified-bundle --output .\data\s7-development\f25\export
.\.venv\Scripts\python.exe -m visualization --bundle .\path\to\verified-bundle --output .\data\s7-development\f25\db-effects --view effects --layer db --trace cluster052 --metric hit_rate --capacity 0.05 --statistic relative_change_pct
~~~

The first command renders the standard pack using each available layer and trace. Use a single-view command for another capacity, scan, metric, policy or repeat. Use --help for valid view names and filter flags. Start the dashboard with the command below to choose filters interactively and download PNG (2,940 × 1,620, 300 dpi) or SVG.

~~~powershell
.\.venv\Scripts\python.exe -m dashboard.server
~~~

The resulting mapping.json records the selected conditions, source identity, input checksums, receipt digest and exact evidence for each point. Data rows are one-based and exclude the CSV header. Raw paths identify run metadata artifacts, which link to the request-level logs. A paired chart keeps separate references for the paired table and component policy medians. The recovery chart records treatment and matched control raw paths. Choose a new path for each export.

The offline CLI fully rechecks modern development/pilot bundles with completed verification and official core bundles with official verification. The dashboard checks the completed receipt inventory for the tables it consumes on each request for modern data. This guards against table/receipt inconsistency. A full raw and derived verification is performed by the offline CLI. Legacy inputs receive a read-only raw and numerical recheck on each load and can take longer. Official output requires the current receipt and the complete core scope. Archive download is optional for independent reproduction.

## Verification and screenshots

- Original inventories and source row counts are in [original-plots.json](evidence/f2_5/original-plots.json).
- [Before, dashboard chart](../../dashboard/screenshots/04-charts.png) and [before, original F1.5 DB capacity figure](evidence/f2_5/before-db-capacity.png).
- [After, same pilot DB conditions](../../dashboard/screenshots/08-supplementary-db.png) and [after, relative paired hit-rate effects](../../dashboard/screenshots/09-supplementary-effects.png).
- [After, actual five-repeat distribution](evidence/f2_5/after-five-repeat-distribution.png).
- [Validation results](evidence/f2_5/validation.json) record bundle exports, source checks and frozen evidence checks.
- Run .venv/Scripts/python.exe -m unittest dashboard.tests.test_dashboard visualization.test_visualization for targeted tests. The chart checks cover missing heatmap cells, actual capacity spacing, signed effects, undefined effects, single and multiple repeats, censoring, raw lineage, formats and path containment. Run node dashboard/tests/browser.mjs --visualization-only with the local dashboard running for the visualization walk-through.
- Generate original figure contact sheets and the inventory with the command below. Supply the local F1.5 or S6 development evidence when available.

~~~powershell
.\.venv\Scripts\python.exe -m visualization.audit --bundle .\results\development\s6-db-parity .\results\pilot\s7-rc1 .\data\s7-development\f15\final-pilot .\data\s6-development\paired-sim-01 --output .\data\s7-development\f25\original-review
~~~

No official result bundle was available for a real-data visualization pass. Missing multi-capacity conditions and censored recovery were tested with labeled fixtures. PNG and SVG inspection checks rendering and format. The CSV and raw comparisons establish the numerical inputs and sampled artist tests validate how they are plotted.

The three supplementary exports contain 88 charts (176 image files). The audit checked 556 source-row references, including per-repeat, paired component and recovery window values. File sets, byte counts and SHA256 digests match all 142 RC1 and all 142 F1.5 pilot files.
