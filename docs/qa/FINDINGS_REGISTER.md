# Consolidated findings

[F1.5 final disposition](FINAL_FINDINGS_DISPOSITION.md) records the current evidence for every finding under the validated candidate. F15-01 and F15-02 are documentation corrections discovered in the final audit.

## F15-01 · Reproducibility instructions

The old setup put the full suite before the pilot prerequisite used by the maintained reviewer tests. The tests read the path named in `THINH_PILOT` and otherwise use a historical local path unavailable in a new clone. README now prepares a fresh prerequisite pilot, restores the QA project settings, and provides the environment variable before pytest. [Fresh clone reproduction](FRESH_CLONE_REPRODUCIBILITY.md)

## F15-02 · Official output staging

The old official command wrote its output inside the Git-visible `results/` tree. The evaluator reads Git status after writing outputs and requires a clean evaluator for official completion. The README and runbook use ignored staging until official verification succeeds. The staging and publication paths were checked with `git check-ignore`; final-pilot evaluation uses the same clean otherwise untouched checkout. [Official benchmark runbook](OFFICIAL_BENCHMARK_RUNBOOK.md)

F1.4 revalidates previous scientific findings; no new confirmed production defect was established.

## T-001 · Medium

- **Reviewer** · Thinh
- **Severity** · Medium
- **Confidence** · Confirmed
- **Tested SHA** · 8c5895848ecdade7a9d7a6cb25a08e291c81d3a5
- **Location** · measure/aggregate.py:124–132
- **Expected** · Recovery claims contain both treatment and matched control IDs and raw paths
- **Actual** · All nonzero scan conditional median groups omit control; counts and rates also omit it
- **Reproduction** · .venv/Scripts/python.exe docs/qa/evidence/reproduce_f1_1.py data/s7-development/f11/probes-NEW
- **Evidence** · evidence/probes.json; evidence/f1_2/; F1_2_FIX_REPORT.md
- **Root cause** · Summary lineage uses treatment raw_path alone
- **Scientific impact** · Pilot arithmetic independently matched; claims are not independently traceable from their listed sources
- **Proposed correction** · Propagate repeat-linked control provenance through each recovery summary; keep sample counts
- **Regressions** · Five repeats; censoring, unavailable controls, zero self-controls; metrics unchanged
- **Status** · Fixed in F1.2. Same-raw numerical comparison and original regression pass. F1.4 original reviewer publication assertions passed on immutable F1.3 pilot; multi-repeat lineage and integrity fixtures re-executed.

## F11-01 · Medium

- **Reviewer** · F1.1 audit
- **Severity** · Medium
- **Confidence** · Confirmed
- **Tested SHA** · 8c5895848ecdade7a9d7a6cb25a08e291c81d3a5
- **Location** · measure/aggregate.py:85–122
- **Expected** · Observation and paired recovery claims expose every causal input
- **Actual** · Ordinary recovery_requests and 8 nonzero paired claims omit control provenance
- **Reproduction** · .venv/Scripts/python.exe docs/qa/evidence/reproduce_f1_1.py data/s7-development/f11/probes-NEW
- **Evidence** · evidence/probes.json; evidence/recovery_and_plan.json; evidence/f1_2/; F1_2_FIX_REPORT.md
- **Root cause** · Observation and paired aggregators build lists separately from recovery summary
- **Scientific impact** · A reader cannot reproduce the recovery difference from the cited inputs alone
- **Proposed correction** · Use shared recovery evidence construction for all claim families; handle both policies and every repeat
- **Regressions** · Check paired treatment/control roles, path and ID dedup, sample counts independent of provenance cardinality
- **Status** · Fixed in F1.2. All ordinary and paired recovery claims carry matched controls. F1.4 original reviewer publication assertions passed on immutable F1.3 pilot; multi-repeat lineage and integrity fixtures re-executed.

## T-002 · Medium

- **Reviewer** · Thinh
- **Severity** · Medium
- **Confidence** · Confirmed
- **Tested SHA** · 8c5895848ecdade7a9d7a6cb25a08e291c81d3a5
- **Location** · measure/verify.py:141–155; measure/runner.py:100–105
- **Expected** · Completed evaluation exposes and verifies complete derived evidence
- **Actual** · Missing map or image, altered mappings/images or missing receipt are accepted by development verification
- **Reproduction** · .venv/Scripts/python.exe docs/qa/evidence/reproduce_f1_1.py data/s7-development/f11/probes-NEW
- **Evidence** · evidence/probes.json; evidence/f1_2/; F1_2_FIX_REPORT.md
- **Root cause** · Verifier checks raw and present tables, not complete derived inventory; runner writes receipt after verify
- **Scientific impact** · A completed bundle can lose the figures and still receive successful audit output; no change to raw values demonstrated
- **Proposed correction** · Distinct raw and completed scopes and validated phase transition; deterministic mapping and inventory/digest verification
- **Regressions** · Every probe, plus valid legacy raw and valid completed official/dev cases
- **Status** · Fixed in F1.2. Completed versus raw and official gates; version 2 receipt. F1.4 original reviewer publication assertions passed on immutable F1.3 pilot; multi-repeat lineage and integrity fixtures re-executed.

## F11-02 · Medium

- **Reviewer** · F1.1 audit
- **Severity** · Medium
- **Confidence** · Confirmed
- **Tested SHA** · 8c5895848ecdade7a9d7a6cb25a08e291c81d3a5
- **Location** · measure/verify.py:147–155
- **Expected** · A completed receipt requires the derived tables
- **Actual** · When all recognized derivatives are absent verification can fall through to raw success
- **Reproduction** · .venv/Scripts/python.exe docs/qa/evidence/reproduce_f1_1.py data/s7-development/f11/probes-NEW
- **Evidence** · evidence/probes.json; evidence/f1_2/; F1_2_FIX_REPORT.md
- **Root cause** · Directory/CSV presence gates checks instead of receipt/explicit intent
- **Scientific impact** · Evidence delivery can lose claims/tables as a group
- **Proposed correction** · Require derived completeness by scope; preserve raw-only inspector
- **Regressions** · Missing derivatives together and individually; explicit raw succeeds without verified-evaluation label
- **Status** · Fixed in F1.2. Whole-derivative absence is rejected. F1.4 original reviewer publication assertions passed on immutable F1.3 pilot; multi-repeat lineage and integrity fixtures re-executed.

## ENV-01 · High (QA)

- **Reviewer** · Hau and F1.1 audit
- **Severity** · High (QA)
- **Confidence** · Confirmed
- **Tested SHA** · 132ccb00fdb5b8e23de74c6311f6d23aada715b0
- **Location** · review environment; docker-compose.yml
- **Expected** · Exact CPython and usable isolated PostgreSQL
- **Actual** · Hau used 3.12.10 with no Engine. Local has 3.12.5 and Compose but Engine offline
- **Reproduction** · python --version; python -m pip check; docker info; docker compose version
- **Evidence** · PR_REVIEW_REPORT.md; F1_1_AUDIT_REPORT.md
- **Root cause** · Hau interpreter mismatch and unavailable local/reviewer Engine endpoint
- **Scientific impact** · Live validation incomplete for Hau and this audit
- **Proposed correction** · Provision exact interpreter and isolated Engine/DB
- **Regressions** · Execute F1.3 live prerequisites and cases
- **Status** · F1.2 environment operational. Hậu review remains historical. Owner technical QA remains F1.3. F1.3 isolated Engine/PostgreSQL/HTTP startup passed.

## ART-01 · Low

- **Reviewer** · F1.1 audit
- **Severity** · Low
- **Confidence** · Confirmed
- **Tested SHA** · 132ccb00fdb5b8e23de74c6311f6d23aada715b0
- **Location** · Hau 03_TEST_LEDGER.csv row 15
- **Expected** · 15 valid fields and evidence per case
- **Actual** · H31 has 16 fields; 29 original H group definitions unavailable
- **Reproduction** · Parse with stdlib csv.reader and count field widths
- **Evidence** · evidence/review_inventory.json; TECHNICAL_QA_LEDGER.csv
- **Root cause** · Unquoted comma; partial exported ledger
- **Scientific impact** · Tracking confidence reduced; dry-run remains evidenced
- **Proposed correction** · Quote field in subsequent reviewer export; recover original definitions
- **Regressions** · Validate CSV shape and reconcile mapped IDs to Kit separately
- **Status** · Consolidated CSV field widths verified. Original reviewer file preserved. Missing original IDs remain unmapped. The owner supplied the 45 original groups in F1.3; the active ledger now uses those definitions.

## QA-01 · High (QA)

- **Reviewer** · Hau and Thinh
- **Severity** · High (QA)
- **Confidence** · Evidence-backed
- **Tested SHA** · 132ccb00fdb5b8e23de74c6311f6d23aada715b0
- **Location** · technical and scientific QA ledgers
- **Expected** · Coverage with reproducible test receipts and scoped environment
- **Actual** · Live H gaps; T30/T31 fail; Linux input-only; T36 optional not run
- **Reproduction** · Use ledgers and follow F1.3/F1.4
- **Evidence** · TECHNICAL_QA_LEDGER.csv; SCIENTIFIC_QA_LEDGER.csv
- **Root cause** · Environment blockers and bounded review scope
- **Scientific impact** · Release scope and confidence must remain explicit
- **Proposed correction** · Run isolated technical matrix and independent scientific tests on fixed candidate
- **Regressions** · Capture JUnit, command exits, live parity and portability evidence
- **Status** · F1.2 verification complete in scoped tests. Owner technical and scientific coverage plans continue in F1.3/F1.4.

## SUS-01 · Medium

- **Reviewer** · F1.1 audit
- **Severity** · Medium
- **Confidence** · Confirmed in controlled F1.2 tests
- **Tested SHA** · 8c5895848ecdade7a9d7a6cb25a08e291c81d3a5
- **Location** · measure/runner.py:94–115; measure/verify.py:110–114
- **Expected** · Interrupted finalization cannot look completed
- **Actual** · Faults during table/claim writes, plotting, receipt publication and marker removal retain pending state; completed verification rejects.
- **Reproduction** · Later fault fixture: make evaluation fail after raw completion, verify both scopes
- **Evidence** · F1_1_AUDIT_REPORT.md; evidence/f1_2/; F1_2_FIX_REPORT.md
- **Root cause** · Finalization markers represent different phases and verifier does not explicitly reconcile them
- **Scientific impact** · Possible ambiguous delivery status after failure
- **Proposed correction** · Define receipt precedence and transactional completion semantics
- **Regressions** · Inject failures in aggregation/plots/verify; enforce raw-only visibility and reject completed verification
- **Status** · Confirmed finalization loophole under fault injection. Fixed with exclusive pending marker and completed-scope rejection.

## SUS-02 · Medium

- **Reviewer** · F1.1 audit
- **Severity** · Medium
- **Confidence** · Not reproduced
- **Tested SHA** · 8c5895848ecdade7a9d7a6cb25a08e291c81d3a5
- **Location** · src/cachepol/service.py:69–164; driver.py:129
- **Expected** · Reset/phase boundaries cannot mix generations or SQL counts
- **Actual** · Condition lock and active request guards exist; independent live reset/outage contention not repeated here
- **Reproduction** · F1.3 isolated slow DB and overlapping control requests
- **Evidence** · TECHNICAL_QA_LEDGER.csv
- **Root cause** · No source defect identified
- **Scientific impact** · Potential counter attribution only if a guard fails
- **Proposed correction** · Run live boundary and outage checks before proposing changes
- **Regressions** · Controlled overlap, latency timeout, interrupted phase; compare generation and SQL deltas
- **Status** · Not reproduced with real blocked SQL and concurrent reset. No service implementation delta. Broader faults remain F1.3. F1.3 real cancel, terminate, client timeout, mixed misses and reset generation checks found no defect.

## F13-01 · Low

- **Reviewer** · Công / F1.3
- **Severity** · Low
- **Confidence** · Confirmed
- **Tested SHA** · 0bf58263030b4b7a1d48be6029bc4930e5be69c0
- **Location** · measure/runner.py postgres_up and measure/cli.py
- **Expected** · Distinguish unavailable Engine, invalid Compose and PostgreSQL startup without leaking secrets
- **Actual** · Old CLI exposed only a generic CalledProcessError for the isolated absent named pipe
- **Reproduction** · Process-scoped DOCKER_HOST missing named pipe; historical and new CLI delegation
- **Evidence** · evidence/f1_3/docker-diagnostic-before-after.json
- **Root cause** · Composition subprocess output is captured and generic CLI handler reports only an exception class
- **Scientific impact** · Setup troubleshooting only
- **Proposed correction** · Engine preflight and bounded stage-specific redacted guidance
- **Regressions** · Three independent stage failures plus real missing-pipe retest
- **Status** · Fixed in F1.3. Historical cause of Docker pipe loss remains ROOT_CAUSE_UNKNOWN.

## F13-02 · Medium (runtime observation)

- **Reviewer** · Công / F1.3
- **Severity** · Medium (runtime observation)
- **Confidence** · Confirmed server timeout mechanism
- **Tested SHA** · 0bf58263030b4b7a1d48be6029bc4930e5be69c0
- **Location** · src/cachepol/db.py Database.seed; historical COPY seed_input
- **Expected** · Cancelled seed rolls back fully, no completed receipt, later explicit seed succeeds
- **Actual** · Controlled SQLSTATE 57014 reproduced timeout; zero partial rows and 3000 successful verified rows after restore
- **Reproduction** · pytest tests/test_f13_runtime.py -k copy_statement_timeout
- **Evidence** · evidence/f1_3/postgres-faults.json; evidence/f1_3/full-junit.xml
- **Root cause** · PostgreSQL server deadline; trigger of historical latency spike unknown
- **Scientific impact** · An interrupted admin seed aborts its attempt without official results
- **Proposed correction** · Preserve atomic rollback and run heavy QA sequentially; no timeout change justified
- **Regressions** · Real timeout, cleanup, independent bytes, repeat seed and no workload SQL counters
- **Status** · Investigated. No product defect found in rollback or reporting.
