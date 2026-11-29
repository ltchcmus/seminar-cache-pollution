# Final QA pilot report

The clean public checkout measured at `d7fdd5d6144cf68fcce0a93cdab5ce0f327908d6` with the source digest in [identity.json](evidence/f1_5/identity.json). After the 874-test regression and smoke, `measure reproduce --profile pilot-paired --purpose pilot --offline` exited 0 in **305.74 seconds**. It used the fresh project `cachepol-f15-final`, port 55445 and PostgreSQL 16.15. The DB contained exactly 6,896 workload keys and 7,061,504 payload bytes. The independent SQL query checked every key and its full deterministic payload. The first seed inserted 6,896 rows and each subsequent seed inserted zero.

| Layer | Scan | Policy | Requests including warmup | MISS / reads including warmup |
| --- | ---: | --- | ---: | ---: |
| SIM | 0% | LRU | 60,000 | 36,818 modeled |
| SIM | 0% | Two-hit | 60,000 | 41,269 modeled |
| SIM | 25% | LRU | 60,000 | 38,217 modeled |
| SIM | 25% | Two-hit | 60,000 | 42,099 modeled |
| DB | 0% | LRU | 12,000 | 8,916 actual SELECTs |
| DB | 0% | Two-hit | 12,000 | 9,312 actual SELECTs |
| DB | 25% | LRU | 12,000 | 9,124 actual SELECTs |
| DB | 25% | Two-hit | 12,000 | 9,452 actual SELECTs |

The independent replay audited **288,000 decisions**, with warmup excluded from measured totals. It checked phase boundaries, hit and miss flags, modeled reads, actual SQL attempts, successful reads and errors, logical resident and ghost accounting, peaks, hot-set retention, recovery and censoring, HTTP percentiles and throughput. The DB parity script matched all **48,000 requests** to simulation using the four exact DB descriptors. F1.5 retains the observed adverse result for Two-hit. For example, at 25% scan, measured actual SELECT attempts per 1,000 requests were 758.8 for LRU and 782.1 for Two-hit. Each pilot condition has one repeat.

The independent audit passed 15 tests. It checked raw accounting, claims against linked exports, source lineage, all 20 plot mappings, PNG/SVG artifacts, and rejection of a missing mapping. Visually inspected all 20 rendered PNG figures. Titles, axes and legend units distinguish actual DB reads from modeled SIM reads, memory is logical bytes, matched-control series and scan facets are labeled, and unavailable series are explicitly marked. The unavailable panels have default empty axis ranges. The image inventory validates the 40 rendered files. [Pilot summary](evidence/f1_5/pilot-summary.json) · [DB parity](evidence/f1_5/db-parity.json) · [Independent JUnit](evidence/f1_5/oracle-junit.xml) · [SQL audit](evidence/f1_5/postgres.json)

The complete authoritative pilot is retained locally in the main repo under `data/s7-development/f15/final-pilot/`. The compact SHA256 inventory in Git identifies all 142 files. The earlier regression pilot, smoke, development fixture and original logs are retained under `data/s7-development/f15/`. [Pilot inventory](evidence/f1_5/pilot-files.json) · [Retained evidence inventory](evidence/f1_5/retained-local-files.json)

Standalone verification passed for raw and completed development scopes. Official scope rejected the pilot with exit 1. A separate copy of raw and run manifests produced a completed bundle that also passed verification. All 76 raw files, 14 table/export and mapping files, and 20 PNGs matched byte for byte. The 20 SVGs were identical after normalizing generation timestamps and renderer-assigned IDs. The receipt records the resulting different SVG digests. The original 142-file inventory matched before and after the verification and regeneration checks. The 1,024 claims link back to verified rows and source runs. [Verification commands and exit codes](evidence/f1_5/commands.json) · [Regeneration receipt](evidence/f1_5/reevaluation.json)
