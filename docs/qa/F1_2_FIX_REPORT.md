# F1.2 defect resolution

Starting commit `222f1907cd333c175e8e82933dc1a73888602013` on `fix/rc1-qa-findings` matched the remote. Both original review heads remain ancestors. F1.1 artifacts supplied the original 16-probe baseline, JUnit-backed historical counts and immutable RC1 pilot. No separate development repository was used. The final delivery records the branch tip and remote verification after push.

## Environment and real execution

Docker Desktop was already operational at F1.2 entry. The F1.1 error was a missing `dockerDesktopLinuxEngine` named pipe. The prior Docker Desktop startup state was not recorded, so the exact trigger for that outage cannot be recovered. Current client and server both answer through `desktop-linux` at 29.6.1, Compose is v5.3.0, the Docker Desktop backend and WSL2 distro are running, WslService is running and the manual com.docker.service is stopped. This working WSL2 configuration required no privilege elevation, restart or context change. [Commands, outputs and original error](evidence/f1_2/docker-diagnosis.json)

The isolated `cachepol-f12-qa` project used loopback port 55439 and a new owned volume. Compose validates, PostgreSQL 16.15 is healthy and `SELECT version(), 2+3` returned the actual server version and 5. First seed verified and inserted 6,896 workloads' union keys. Re-seed verified all keys with zero inserts. The actual Uvicorn/local PostgreSQL smoke produced all six expected match counts. Original and counterexample SQL-count vectors were 6/6/5 and 2/8/2 respectively. The evidence includes HTTP status, cache hit bit, independent per-phase PostgreSQL calls and SELECT headers as recorded by the driver. [SQL and HTTP evidence](evidence/f1_2/postgres-http.json)

## Findings disposition

| Finding | Result |
| --- | --- |
| T-001 and F11-01 | Fixed within aggregation. Ordinary recovery medians, conditional medians, rates, recovered/censored/unavailable counts and paired differences retain treatment and all relevant matched controls. Paths and IDs are ordered and deduplicated, including self-controls. Run pairing and sample counts retain their contract meanings. |
| T-002 and F11-02 | Fixed. Public verification requires complete v2 evaluation by default. Missing receipt, mapping, images or an entire derived directory fails. Explicit raw verifies run integrity separately. Official verification requires the frozen core coverage, official purpose and matching evaluator source. |
| SUS-01 | Confirmed as an ambiguous finalization state. The prior runner exposed raw completion before evaluation and verification depended on whatever derived paths happened to exist. Fixed by exclusive pending evaluation marker and validated final receipt. Fault injection covers table aggregation, claim publication, figure render, receipt publication and the final marker transition. |
| SUS-02 | Three existing real SQL-barrier concurrency cases passed. Reset and phase controls returned refusal while three same-key SELECTs were in flight; each policy recorded exactly three backend calls and the expected duplicate completions. No production service change. A separate cancellation probe passed for LRU and Two-hit. A PostgreSQL table lock held a genuine miss while the client timed out. Reset returned 409 and kept generation 1 until the SELECT drained. Exactly one old-generation miss completed, then reset advanced to generation 2, cleared counters and resident/ghost state, and the next request returned MISS. Health/prewarm added zero application SELECTs. See [disconnect/reset trace](evidence/f1_2/disconnect-reset.txt). |
| ART-01 | Original Hậu CSV remains identical. Consolidated CSV normalizes H31 and has consistent field widths. Missing original H definitions remain explicitly marked unknown. |
| ENV-01 / QA-01 | Local runtime, Engine, database and HTTP are operational. Remaining QA is assigned to the owner in F1.3 and F1.4. |

Both submitted patches were reviewed. The T-001 proposal covered summary paths only and did not address ordinary or paired recovery claims. The T-002 proposal gated checks on receipt presence and validated only figure inventory names/counts and file existence. The implementation extends these ideas with explicit stage selection, deterministic derived-data comparisons, validated receipt, actual file format and inventory digests, and transaction completeness. Cache algorithms, raw producers and predeclared scientific semantics remain unchanged. [Findings register](FINDINGS_REGISTER.md) · [Verification and legacy procedure](../EVALUATION.md#f12-verification-and-legacy-evidence)

## Verification cases and historical evidence

| Probe | RC1 exit | F1.2 exit |
| --- | ---: | ---: |
| baseline | 0 | 0 |
| missing mapping | 0 | 1 |
| missing png | 0 | 1 |
| missing svg | 0 | 1 |
| missing receipt | 0 | 1 |
| duplicate mapping | 0 | 1 |
| wrong name | 0 | 1 |
| wrong layer | 0 | 1 |
| modified values | 0 | 1 |
| corrupt png | 0 | 1 |
| broken claim | 1 | 1 |
| stale table | 1 | 1 |
| invalid raw digest | 1 | 1 |
| invalid receipt digest | 0 | 1 |
| removed derivatives | 0 | 1 |
| explicit raw inspect | 0 | 0 |

All 11 prior incorrect acceptances now reject. The three original rejection cases and both positive controls retain their dispositions.

The post-fix matrix reuses the F1.1 harness with the source set to the separately regenerated root and worker count set to three. Each case gets a disposable full copy. See [pre-fix probe inputs and exits](evidence/probes.json) and [post-fix inputs and exits](evidence/f1_2/probes-after.json). The raw positive control still calls the independent inspector directly, and the maintained tests also exercise the explicit public raw scope.

The original T-001 reviewer test fails on unchanged RC1 and both original T-001/T-002 tests pass on the separately re-evaluated bundle. The 60 maintained tests cover five-repeat provenance, missing or wrongly associated controls, all-censored and mixed outcomes, single-layer inventory, verified plot data, receipt corruption, unsafe and duplicate inventory entries, and partial evaluation. Each of five injected failure points retained a pending marker and prevented completed verification. An earlier regeneration exposed a recovery-series ordering mismatch introduced by the plotting refactor. The failed root was retained, and selection was corrected to use the same sorted groups as the renderer. Regeneration into a new root then passed. The separate original reviewer oracle selection executed 60 cases successfully. Three historical archive assertions use a legacy completed fixture and were excluded from that selection, since equivalent and stronger negatives were exercised on the v2 fixture. [Original RC1 failure](evidence/f1_2/original-t001.txt) · [Original reviewer regressions on repaired evaluation](evidence/f1_2/fixed-reviewer-regressions.txt) · [Independent oracle run](evidence/f1_2/reviewer-oracles.txt)

All 142 tagged pilot files match their RC1 Git bytes and were SHA-256 hashed. The separate re-evaluation retains 86 byte-identical files under raw and execution manifests. All 5,276 rows across 12 CSV exports match in fields outside the intended lineage change. Figure input data matches after excluding lineage paths, and the Markdown table is byte-identical. The original measured source remains in the run manifests and the re-evaluation source is recorded separately in the v2 receipt. The receipt contains 57 artifacts including the complete figure inventory. [Invariance and receipt](evidence/f1_2/invariance.json)

## Regression execution

First attempt ran all 752 cases. Result was 751 passed, one failed and one warning in 976.76 seconds. The failed real DB parity case was cluster052 s25 / LRU. PostgreSQL canceled an administrative seed COPY at its existing statement timeout. Parallel evidence probes were running during this attempt, but the cause of the timeout beyond the server's stated deadline is unverified. The timeout and application configuration were retained. [First suite log](evidence/f1_2/full-pytest.txt) · [PostgreSQL error](evidence/f1_2/first-full-postgres-log.txt)

The exclusive retry against the same isolated PostgreSQL passed **752 tests in 792.01 seconds**. JUnit confirms zero failures, errors or skips, including 22 real service/DB tests and all four full 12,000-request HTTP/PostgreSQL parity tests. The only warning is the existing Starlette TestClient/httpx deprecation. Executable/test SHA-256 fingerprints still match the tested candidate. Original JUnit is retained locally, and the published XML omits the hostname. The isolated PostgreSQL service was stopped after QA and its volume was retained. [Final suite log](evidence/f1_2/full-retry-pytest.txt) · [JUnit](evidence/f1_2/full-final-junit.xml) · [Counts and shutdown](evidence/f1_2/full-summary.json)

CPython 3.12.5 and dependency consistency are recorded in the diagnosis. Core dry-run confirmed 360 SIM + 20 DB, 380 total and 21,840,000 requests. Every official condition retains repeats 1–5. The frozen scientific paths compare identical to RC1. [Source and execution plan](evidence/f1_2/source-and-plan.json)

## Files changed

Evaluation code changes are confined to `measure/aggregate.py`, `measure/plots.py`, `measure/verify.py`, `measure/runner.py` and `measure/cli.py`. The new maintained regression module is `tests/test_evaluation_completion.py`. The two existing test callers explicitly select the internal table-only stage while retaining their original assertions. Documentation changes cover README, EVALUATION, the QA reports, ledgers, findings, fix plan and AI log. Compact command/evidence files are under `docs/qa/evidence/f1_2/`. Both original reviewer directories and historical results compare unchanged.

## F1.3 handoff and scope

Use the [owner QA plan](F1_3_QA_PLAN.md), [technical ledger](TECHNICAL_QA_LEDGER.csv), [scientific ledger](SCIENTIFIC_QA_LEDGER.csv) and [updated fix plan](FIX_PLAN.md). Remaining tasks include clean-host replay, more cancellation/recovery and phase contention scenarios, independent SQL and resource stability, packaging and broader F1.4 scientific validation. Legacy image validation proves structural validity and stored-byte integrity against the receipt. Numerical inputs are checked separately from rendered pixels. This stage uses development QA within the fixed design. It preserves the official matrix, main and RC1 tag.

Final verdict · **READY FOR F1.3.** Mandatory local Docker, SQL, HTTP, full regression, invariance and corruption gates passed. The exact earlier Docker outage trigger remains unverified. Outstanding expanded QA continues in the owner plan.
