# AI usage log

| Date (Asia/Saigon) | Member context | Tool | Actual task | Verification | Decision |
|---|---|---|---|---|---|
| 2026-11-27 | Công, sole core owner | Codex, PowerShell, Python, Git, Docker | Read user S0 request and all 37 Kit inventory files; initialize new local repository, copy initial contracts, audit inconsistencies, create fixture-only independent list oracle and aabbaabb fixture, configure isolated Python environment | Kit SHA256 inventory, fixture exact-byte hashes and CSV/JSON/expected comparisons; real environment/install/import commands recorded under docs/s0 | Accepted administrative updates; preserved scientific semantics; recovery/counter/min-budget/RNG/snapshot/timing proposals remain pending in CONTRACT_AUDIT.md |

No core implementation, official benchmark, independent Hậu QA, dataset acquisition or research result was generated. Fixture raw_example timings were already explicitly artificial in Kit and remain test-only. No model version or human signoff is inferred. See S0_REPORT.md for actual failures, limitations and command outcomes.

Actual correction: initial staged whitespace check returned 1 because Windows-generated JSON/CSV used CRLF while byte-preserving Git attributes retained those endings. New text was normalized to LF, fixture README/new-fixture hashes and contract provenance were recomputed, and the fixture oracle was rerun successfully. Original Kit fixture data bytes remain unchanged. This also prevents README hash differences after checkout.
