# S6 — evaluation, statistics, visualization and evidence verification

Developer implementation/verification by Công, 2026-11-28 (Asia/Saigon). No official benchmark, S7 candidate freeze, independent human QA or research conclusions are claimed.

## 1. Starting and final revision

Starting HEAD/origin feature: `67996078eb4130c51961477a48d99208efac4dd0`. Author configuration: `LeThanhCong <ltchcmus@gmail.com>`. Branch `feat/research-core`, origin https://github.com/ltchcmus/seminar-cache-pollution. Main/origin main remain `70fa2f0452de932a786d9eeeb71fe71dceb4acbf`. Fetch/preflight and baseline completed before implementation. The final revision is the S6 commit containing this report, resolvable with `git log -1 --format=%H -- docs/S6_REPORT.md`; its literal local/remote SHA and clean-tree publication check are reported in the final delivery. A commit cannot truthfully embed its own hash.

## 2. Files created and changed

Created `measure/{reader,statistics,recovery,aggregate,plots,verify}.py`, `tests/{evaluation_support,test_aggregate,test_verify,test_plots,test_evaluation_integration}.py`, `scripts/{evaluate_development,check_evaluation_oracles,audit_evaluation_storage,review_evaluation}.py`, `docs/EVALUATION.md`, this report and compact `docs/s6/` evidence. Updated `measure/cli.py`, `measure/runner.py`, README, AI-LOG and the S6 development-data ignore rule. Three obsolete S5 CLI stub assertions were adapted in `tests/test_cli.py`; the same parametrized cases remain. Other baseline tests/fixtures, all S1–S5 producer source, data manifests/index, dependency pins and seven normative scientific artifacts are unchanged.

## 3. Architecture

Streaming reader → independent manifest/coverage/raw audit → normalized per-run metrics → pure statistics/recovery → long-form CSV/claims/Markdown → headless plots → fresh verification. Reader/verifier import no producer simulator, driver, policy or evidence verifier. The verifier independently enumerates expected coverage from frozen configuration/index rather than invoking producer planning or accepting whichever rows exist. Public signatures remain frozen. Rendering uses shared tested pure statistics; independence means raw audit versus producer evidence, not separately implemented duplicate statistical libraries or human QA.

## 4. Metrics and conventions

Measured=pre+scan+post; warmup remains separately reported. Issued/success/error/hit/miss/bytes, rates, reads/1000, admissions/classified rejects, resident/ghost evictions/bytes, memory, hot retention, latency, throughput, sampled RSS and CPU are exported with units/null reasons. Modeled misses and actual SQL observations never merge. HTTP nearest-rank p50/p95/p99 are calculated per run from successful content-valid measured requests, then summarized across repeats.

Type 7 IQR was selected before official measurement: h=(n−1)p, linear interpolation; IQR=q3−q1; spread=max−min. Export n_total/n/n_missing, median/min/max/q1/q3/IQR/spread without presentation rounding. Zero deterministic count spread is valid and does not imply five independent real-world samples. Missing is never zero.

## 5. Pair semantics

Change−LRU is the signed absolute delta; rate percentage points=100×delta; relative change=100×delta/baseline; reduction=100×(baseline−change)/baseline. Zero baseline gives null with reason. Pair exact condition/repeat/workload/B/source/config/machine/environment, form differences before repeat summaries. LFU remains supplementary SIM. Positive/negative/neutral conditions are retained. Claims include paired distributions, not only marginal medians.

## 6. Recovery

Use explicit S2 matched-control metadata and corresponding 30 windows. SIM W1000/post30000, DB W200/post6000, threshold .95 of each control window, first three consecutive qualifying windows, end of third window. Zero-control indices and all percentage-point gaps are retained. Never recovered=null+censored with full limit; missing control=unavailable, never pre-average or imputed limit. Summaries distinguish recovered/censored/unavailable and conditional recovered-only median/spread.

Development examples validate offsets and retain unfavorable conditions: polluted SIM LRU4000/Two-hit3000 post requests in each of five repeats; historical DB LRU800/Two-hit1200 in their one repeat. These demonstrate implementation behavior on the preselected development subset, not an official recovery advantage or recommendation. Censor edge cases, including all-censored groups, use handcrafted oracle tests.

## 7. Independent verification

Audit schema versions, strict JSON/types/null reasons, exact artifact coverage and stored/logical hashes/lengths/counts/CRC, run/receipt IDs and hashes, immutable plan coverage, purposes, effective budgets/partitions, input/source/base/config/environment, repeat coverage and failure markers. Official source bytes must match the declared clean Git commit/lock. Reconstruct workload CSV SHA from raw requests; recompute counts/bytes/latency/windows/hot set; compare phase and convenience summaries; check snapshots/counter deltas, every SIM memory mutation/peak, DB service boundaries, successful miss SQL flags and PostgreSQL statement-call deltas. DB prewarm content/procedure and no-retry configuration must match across policies.

Core requires360 SIM+20 DB; default core rejects development/pilot/fixture evidence. Imported historical DB collection is explicitly development with origin hashes and no invented historical session. Source epochs remain in separate roots. Published root/analysis CSVs and claims are checked against fresh raw-derived tables. CPU/RSS, hardware attestation and DB intra-phase peaks have explicit verification limits.

## 8. Negative/corruption evidence

Real development copies test missing/duplicate runs, wrong policy/repeat/budget/hash/config/schema/commit/purpose/base identity, tampered requests/phase counts/summary counters/peaks/timing/null reasons/windows/convenience metrics, mixed machine/source, development labeled official, gzip truncation, unexpected retries and changed prewarm. Attack helpers reseal checksums/receipts for semantic corruption, so rejection does not merely rely on stale hashes. Malformed/duplicate-key/nonfinite/unterminated JSONL and tampered derived tables also reject. Compact actual rejection reasons are in `docs/s6/rejections.json`; full test evidence remains locally retained.

## 9. Tables

Frozen root names `summary.csv`, `phase_windows.csv`, `claims.csv`, with identical analysis copies. `evaluation/` also contains per_run_metrics, phase_metrics, paired_comparisons, paired_summary, recovery, recovery_summary CSVs and tables.md. Every row identifies condition/unit; missing-only groups and zero-denominator comparisons retain reasons. Compact SIM development exports are under `docs/s6/development/`; the complete four-run DB collection is public at `results/development/s6-db-parity/`. Full local roots are recorded in the audit manifests. Thịnh should use paired_summary for paired effects and recovery_summary for censor counts/conditional medians.

## 10. Figures

Ten families per represented layer, PNG+SVG: hit rates, modeled reads, actual SELECTs, capacity sensitivity, hot retention, recovery/control curves, HTTP percentiles, logical resident/ghost/peak bytes, paired changes, all-condition trade-offs. Facets separate trace/capacity/scan identities; colors/policy labels are stable, units explicit, medians/min–max and actual n retained. Recovery curves aggregate corresponding windows across actual repeats and show matched controls and censor counts. Missing observations remain gaps/unavailable panels. All development figures carry DEVELOPMENT ONLY. Plot tests validate mappings/facets/units/watermark/files, not OS-dependent pixels. Compact examples and full mapping inventories are versioned; no fake official charts.

## 11. Claims ledger

Observation IDs link metric/condition/unit/value/n/spread/method/baseline/change/source run IDs/raw paths to a summary file and one-based row, figure mapping, verification scope and limitations. Include all marginal conditions, paired changes and recovery counts/rates; conditional median sample counts use recovered runs only. No improvement-based ranking or auto-written research conclusion. CSVs keep raw precision; report presentation rounding is separate. Resolve a claim through its summary_file/row, per-run rows, raw run and referenced logs/boundaries. Development claims cannot become official headlines without official evidence.

## 12. Actual commands

Exact argv/exit codes, logs and XML are in docs/s6. Commands include baseline/full/focused pytest, normal development reproduce, aggregate/verify/plots with explicit development profile, strict-default core rejection, development evidence helper, independent oracle script, storage audit, dependency consistency, compilation, whitespace/security review and ordinary Git publication. See EVALUATION.md/README for runnable commands; use new output roots. No full core execution was invoked.

## 13. One-command workflow

Normal CLI development reproduction runs real preparation, one SIM60000 and DB12000 replay, aggregation,40 PNG/SVG files and final development verification. It writes evaluation.json after the complete pipeline, prints primary-condition measurement rows with actual n/units and explicitly marks development. Raw execution.json retains S5 completion semantics and historical pending_S6 field; evaluation.json and verification.json carry actual evaluation status. The default verifier rejects this two-run root as official core. Failures remain nonzero and preserve evidence.

## 14. Real development evidence

New predetermined20 SIM runs: cluster052/c05/s00+s25/LRU+Two-hit/five genuine repeats,1.2M requests. Existing S5 four full DB parity cases: s00/s25×two policies/repeat1,48k HTTP requests, imported without changing raw bytes. Separate roots/source epochs; no pooling of historical DB latencies with current CLI runs. The ordinary two-run CLI provides the missing-control/unavailable path; final invocation completed in113.12s on this host (not an official runtime). The original three S3 bundles also passed standalone legacy reader validation (legacy_s3_reader.json), without inventing absent S5 session metadata. `oracles.json` independently recomputes raw counts/nearest ranks, recovery offsets and deterministic count spread, and checks all four DB-length simulator adapters versus HTTP outcome sequences/snapshots without claiming HTTP latency parity.

## 15. Actual compression/storage

See storage.json for exact byte census and timestamped scope. Sample gzip1→gzip9 sizes: SIM events4,688,007→3,618,475; SIM requests1,597,938→1,311,468; DB outcomes552,843→501,874; DB requests705,348→532,364 bytes. Full logical hashes round-trip identically. Corresponding logical bytes38,024,456 /93,375,431 /3,530,890 /5,447,188; compression differs by category. These trials are not an assumed optimum for all380 runs. Canonical files stay gzip1; temporary trial derivatives alone are discarded. Imported DB raw duplicates6,180,161 bytes and the equal public raw copy are counted explicitly. No existing evidence deleted; selected canonical roots have no retained uncompressed JSONL duplicates. Metadata/figures, pytest evidence and Git objects are accounted separately.

## 16. Repository/ZIP forecast

Rechecked S5 forecast: SIM2,465,101,920 +DB30,900,805 =2,496,002,725 stored bytes (~2.496GB/2.325GiB), already compressed, versus approximately51.7GB logical. Measured20-run SIM raw inventory has140,517,123 bytes across160 files but28,368,819 bytes of unique content; native Git blob sharing may save storage while preserving all run paths/receipts (publication_sizes.json). Conservatively, Git objects may add another ~2.50GB; final ZIP with both .git and complete raw therefore roughly5GB plus metadata/figures/static data/archive/history overhead. Use ZIP64 and ≥16GB working space; exact pack/ZIP size awaits actual official outputs. S5's ~65-minute execution forecast does not include S6's repeated raw audit/render passes. Evaluation adds substantial parsing/I/O time; do not promise a65-minute end-to-end official run based on S5 alone.

## 17. Public evidence plan

Official GitHub documentation checked2026-11-28: regular Git warning>50MiB/block>100MiB, repository ideally<1GB/strongly<5GB, single push maximum2GiB. Sources and limits are linked in EVALUATION.md/storage.json. Proposed pre-S7 plan: public per-run compressed results, per-file/pre-push size audit, meaningful fast-forward evidence batches conservatively<512MiB per push, no force/history rewrite/one huge initial evidence commit. Fresh unauthenticated clone reads raw and runs prepare/reproduce/verify. Final ZIP includes .git+all claimed raw; if public distribution requires parts, checksum/reassemble/test them and recheck hosting limits. No private Drive/paid LFS dependency, automatic scope reduction, missing raw or full-matrix upload in S6. Confirm actual maximum file/pack sizes at S7.

## 18. Tests and consistency

Baseline:632 passed/330.89s, one existing Starlette TestClient/httpx deprecation. Intermediate full:683 passed/570.55s; JUnit default xunit2 added158 record_property-format warnings, not application failures. Final run uses legacy JUnit format to retain those existing properties without format warnings. Full690 passed/639.83s with one existing deprecation warning; final-source focused81 passed/226.80s. Closing full suite on the locked source: **690 passed/574.23s, one unchanged deprecation warning, zero failures/errors/skips**, retained in closure.xml/closure.txt. Results are summarized in verification_summary.json. All632 baseline cases remain; only the three temporary stub-specific expectations were adapted. Real PostgreSQL parity/integration remains required, with no skips/mocks in those cases. Dependency pins unchanged; pip check/compile/diff/security results recorded.

## 19. Actual bugs and corrections

Initial independent reader sorted selected hot keys lexically rather than retaining frozen frequency/key ranking; an actual historical artifact check rejected it, then the reader ordering was corrected. No producer outcome was patched. Review strengthened convenience-rate/final-state checks, exact plan/import identities, successful serial completions, SIM HTTP nulls, null reasons, scoped chart facets and paired/recovery ledger entries. Obsolete S5 S6-stub assertions were deliberately updated for the authorized implementation. A local test-edit wrapper omitted UTF-8 and raised UnicodeDecodeError before appending a plot test; it was corrected to explicit UTF-8, with no application defect inferred. Earlier outputs/tests remain labeled intermediate rather than final-source evidence. Staged diff checks also found Matplotlib SVG trailing path whitespace; newly generated publication SVG copies alone were whitespace-normalized, preserving plotted values and raw bytes, then staged whitespace checks passed.

## 20. AI log

AI-LOG records actual Changed/Rejected choices: independent raw checks versus trusting summaries, genuine repeats versus copied executions, exact matched controls versus pre-average/imputed censor limits, historical provenance versus invented session IDs, development scopes versus fake official pass, explicit IQR convention and retained unfavorable observations. No fabricated AI defect or teammate signoff.

## 21. Commit and push

Stage message: `feat: implement statistical evaluation and reproducible evidence verification`. Publish source/tests/docs/compact development audit only, after relevant checks. The final delivery verifies local SHA=origin/feat/research-core SHA, upstream tracking and clean tree, with main unchanged. Large ignored runs/downloads/workloads/volumes/.env/.venv are excluded. Security review scans exact local secret literal/patterns without printing values, per-file size and inappropriate paths; review.json records results. No force push, rebase, fake commit or merge into main.

## 22. Limits/blockers

No official measurement, independent Hậu QA or final ZIP/remote full-evidence distribution is claimed. Historical development evidence is not a clean S7 candidate. DB n1 cannot estimate five-repeat variability. CPU/RSS and DB internal peaks remain producer observations; hashes/hardware descriptions are not execution attestation. Imported origin paths reference retained local historical logs. The four-run public DB copy can be verified from a fresh clone without running PostgreSQL; compact SIM exports remain technical demonstrations, not a substitute for publishing full official raw. Full official audit coverage is tested by independent enumeration/negative gates, not by running the380-run matrix in S6. Development execution/tests may share host CPU; their timings are unsuitable for performance conclusions. Publication size is feasible under the proposed batches but actual matrix file/pack/ZIP sizes must be checked at the later gate.

## 23. S6 verdict

**S6 PASS** for implementation and developer acceptance. Full regression, statistical/recovery oracles,27 corruption rejections, real development reader/evaluation, CLI, figures/claims, storage/publication plan and security checks passed. The ordinary commit/push closure and literal local/remote revision are verified separately at final delivery. No official core results PASS or independent human QA is claimed.

Stop at S6. Do not start S7 or merge main.
