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
