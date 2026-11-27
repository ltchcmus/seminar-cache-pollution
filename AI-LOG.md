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
