# AI usage log

| Date (Asia/Saigon) | Member context | Tool | Actual task | Verification | Decision |
|---|---|---|---|---|---|
| 2026-11-27 | Công, sole core owner | Codex, PowerShell, Python, Git, Docker | Read user S0 request and all 37 Kit inventory files; initialize new local repository, copy initial contracts, audit inconsistencies, create fixture-only independent list oracle and aabbaabb fixture, configure isolated Python environment | Kit SHA256 inventory, fixture exact-byte hashes and CSV/JSON/expected comparisons; real environment/install/import commands recorded under docs/s0 | Accepted administrative updates; preserved scientific semantics; recovery/counter/min-budget/RNG/snapshot/timing proposals remain pending in CONTRACT_AUDIT.md |

No core implementation, official benchmark, independent Hậu QA, dataset acquisition or research result was generated. Fixture raw_example timings were already explicitly artificial in Kit and remain test-only. No model version or human signoff is inferred. See S0_REPORT.md for actual failures, limitations and command outcomes.

Actual correction: initial staged whitespace check returned 1 because Windows-generated JSON/CSV used CRLF while byte-preserving Git attributes retained those endings. New text was normalized to LF, fixture README/new-fixture hashes and contract provenance were recomputed, and the fixture oracle was rerun successfully. Original Kit fixture data bytes remain unchanged. This also prevents README hash differences after checkout.

## S0.1 — approved contract freeze

| Date (Asia/Saigon) | Tool/context | Actual change or rejected proposal | Evidence / disposition |
|---|---|---|---|
| 2026-11-27 | Codex for Công; user S0.1 decisions | Changed A02–A06 from pending proposals to approved scientific definitions; contract/config/new raw/descriptor schema v2. Kept RQ, comparison, phases, traces and repeat counts. | CONTRACT_DECISIONS.md resolution matrix, SCHEMA.md, docs/s01 verification; accepted. |
| 2026-11-27 | Contract editing | Rejected the earlier tentative Random.sample recipe in favor of the user-permitted single local seeded shuffle with nested prefixes; pinned identity seed derivation and fingerprints. | Finite RNG nesting/repeat invariance checks, no global RNG mutation or research workload generation. |
| 2026-11-27 | Timing/schema editing | Rejected the inherited client-duration meaning of service_ms for new research raw; it now means separately instrumented server time. Historical artificial v1 fixture bytes/expectations retained, rejected as v2 research input. | Structural negative example and original independent fixture oracle; no latency measurement claimed. |
| 2026-11-27 | Actual editing corrections | A patch attempting delete/add of the same audit path was rejected before any change; used a single rewrite. Inspection then found arrow text decoded through Windows default encoding in SCHEMA.md; restored UTF-8 and used explicit encoding. | Tool failure was an editing error, not a scientific/test failure; subsequent JSON/schema checks and whitespace review recorded in docs/s01. |

Reused the existing Python 3.12.5 venv/lock; no environment reinitialization, dependency installation, production module, S1 work, dataset acquisition, official measurement, remote publication or invented independent acceptance.

## S1 — cache engine

| Date (Asia/Saigon) | Tool/context | Actual Changed/verification entry | Evidence / outcome |
|---|---|---|---|
| 2026-11-27 | Codex for Công; explicit S1 request | Changed from scaffold to three actual bounded policies with frozen signatures, exact decimal partition floor, scalar byte/counter deltas, detached snapshot and resident-only linked frequency buckets. Scientific contract/config unchanged. | src/cachepol/policies.py; policy unit/differential/smoke logs under docs/s1; implemented without DB/HTTP/CLI imports. |
| 2026-11-27 | Independent test construction | Added a separate timestamp/min-victim/plain-list oracle that recomputes memory and imports no production helpers. Compared all state/counters after lookups and completions across seeds 0–9, five budget/fraction pairs, three policies, 1000 operations/case. | 150,000 generated operations; actual lookup/completion counts extracted from JUnit in docs/s1/verification.json. No discrepancy found; no fabricated production bug/fix or independent Hậu acceptance claimed. |
| 2026-11-27 | Coverage review | Changed coverage after initial 263-test pass: added high-frequency LFU eviction/reinsertion case. Earlier low-frequency reinsertion case alone did not establish reset from a high prior count. Added three 100,000-access development smokes. | Final full suite 267 passed, no failures/errors/skips; the coverage addition is not represented as a discovered algorithm defect. |
| 2026-11-27 | Primary-source reading | Read TinyLFU and S3-FIFO authors' abstracts to explain differences in POLICIES.md, without transferring their measurements to this implementation. | Direct original-source links alongside the limited comparison; no replication/performance claim. |

Existing environment reused; no dataset parser/generator, simulator, service, benchmark CLI, evaluation pipeline, official run or S2 work. No rejected AI bug or failing test was invented for this log.

## S2 — real input verification and deterministic preparation

| Date (Asia/Saigon) | Actual change / evidence | Decision and check |
|---|---|---|
| 2026-11-28 | Implemented bounded verified HTTP/local prefix ingestion, strict full-prefix parsing, disclosed first-positive read-size normalization, frozen RNG/budget workload construction and immutable canonical outputs. | Both exact 8 MiB prefixes matched pinned hashes and every supplied P0.2 count. No raw handoff files or source substitution assumed; no policy replay on real workloads. |
| 2026-11-28 | Added jsonschema 4.26.0 plus its actually resolved transitive dependencies, preserving every existing pin. Kept closed descriptor schema unchanged; added linked companion provenance/control metadata instead of extra descriptor properties. | Frozen v2 validators accept all 26 descriptors; pip consistency and full suite passed. No environment reinitialization or global installs. |
| 2026-11-28 | Review found time_span_s used final-first, which can be negative with retained inversions. Added a regression: observed -4.0 where extent is 4; changed prefix/base profiles to max-min without sorting requests. | regression_before_fix.txt exit 1; regression_after_fix.txt exit 0. P0.2 values and all real scientific bytes unchanged. |
| 2026-11-28 | Added short-prefix stream regression: fixed 65536-byte iterator chunks pulled a second chunk for a 4-byte prefix. Bound chunk size by requested prefix length. | bounded_before_fix.txt: 2 failed/2 passed; after fix 4 passed. Real 8 MiB inputs were already valid and their SHA256 unchanged. |
| 2026-11-28 | Strengthened local import to hash copied bytes before publication; verified existing receipt provenance; froze runtime to CPython 3.12.5. Independent validator reconstructs raw→normalized data, checks every real workload row and slow-search budgets. | Intermediate 328 tests, final 329 tests after fresh-clone provenance regression, 26 descriptors, 10 workload hashes, 7 budgets, 15 scientific files identical across roots; generation metadata kept separate. |

An initial multi-file test patch was rejected for a missing patch-line prefix before mutation; it was reapplied as valid patches. Actual failures are retained, not relabeled PASS. Source/license facts came from pinned README/LICENSE with links/hashes/access date. Preparation metadata honestly records precommit dirty working-tree/source hashes; it is not clean-candidate/official measurement evidence. No simulator, PG service, driver, evaluation pipeline, official benchmark or S3 work.

S2 additional actual fix: a fresh-clone regression exposed full equality of historical/current acquisition receipts, incorrectly blocking different dates/methods for identical verified source bytes. acquisition_before_fix.txt exited 1; acquisition_after_fix.txt exited 0. Changed comparison to stable trace/URL/commit/length/hash, preserved first-adoption metadata, and retained wrong-source-identity rejection. Final full suite 329 passed; both real roots regenerated and compared successfully again.

S2 publication review correction: an initial filesystem glob selected ignored __pycache__ bytecode when checking baseline test immutability, so that review attempt exited 1 before completion. Replaced the glob with the baseline tracked Git test list; corrected review exited 0, confirming all existing tests/frozen artifacts/pins unchanged and no publication-pattern findings. No application/test PASS was inferred from the failed review.

## S3 — deterministic sequential replay

| Date (Asia/Saigon) | Actual Changed/Rejected entry | Evidence / disposition |
|---|---|---|
| 2026-11-28 | Added direct CSV replay through the S1 factory, immutable development bundles, scalar/mutation evidence, phase deltas, hot-set observations and post windows. | Frozen run/request/phase/snapshot definitions retained; full suite 493 passed. No DB/HTTP measurements or official benchmark claims. |
| 2026-11-28 | Changed minimal S1 instrumentation: detached fixed-size private scalar view and per-byte-mutation observer. Existing snapshot/public factory semantics preserved. Extracted the identical S2 payload function to a pure shared module, keeping its old import available. | Full S1/S2 regressions retained unchanged; independent oracle checks every outcome, scalar, mutation and phase peak in 90 randomized cases/5085 requests, plus shared fixtures. Five full snapshots/run verified. |
| 2026-11-28 | Rejected fabricating a tiny core descriptor or changing the frozen root fixture_only=false field. Used a tests-only adapter through the same replay with explicit FIXTURE_ONLY sidecars. Rejected recovery from pre averages or missing control. | Core rejects invalid phase lengths; recovery remains null+pending S6, with matched-control identity and 30 observations for real SIM runs. Scientific configuration unchanged. |
| 2026-11-28 | Initial new-test imports omitted the tests package prefix and failed collection. Then an extra handwritten LFU assertion guessed 4 misses even though the independent oracle and simulator agreed on 5. | collection_failure.txt preserves an excerpt; unit_first.txt preserves the failing assertion (108 other tests passed). Fixed imports/assertion, retained oracle cross-check. No production policy defect inferred from this test-authoring error. |
| 2026-11-28 | Timing review moved the final phase clock read to payload completion before final evidence writes. Added a controlled-clock regression proving final log overhead is excluded while previous in-window overhead remains. | timing_boundary.txt: 1 passed; final full suite: 493 passed in 55.57s. No fabricated pre-fix timing failure claimed. |
| 2026-11-28 | Ran the one preselected real-data smoke condition once per policy, repeat 1. Stream-validated all 180000 request/event pairs and their frozen request records, counters, memory, windows and checksums. | DEVELOPMENT_ONLY: 4.46–4.93 s/run, 6.44–7.56 MB/run; illustrative 360-run extrapolation 27.74 minutes/2.47 GB excludes audit. Raw bundles ignored; compact hashes/evidence versioned. No condition/repeat reduction or outcome selection. |

Existing environment/dependency pins reused. Eight frozen scientific artifacts, baseline tests/fixtures and versioned S2 data remain byte-identical. Final full suite adds a controlled-clock case after an intermediate 492-test pass; both logs retained. No independent human QA/signoff, PostgreSQL service, HTTP driver, evaluation pipeline, official matrix, merge into main or S4 work is represented as completed.
