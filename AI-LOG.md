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

## S4 — real PostgreSQL cache-aside application

| Date (Asia/Saigon) | Actual Changed/Rejected entry | Evidence / disposition |
|---|---|---|
| 2026-11-28 | Added digest-pinned PostgreSQL 16.15 Compose project, fixed pool, parameterized reads, transactional COPY/verify seed, deterministic prewarm, actual SQL-boundary counters and FastAPI app using unchanged S1 policies. | Own loopback ports/volume only; generated password stays in ignored .env. Actual Docker/PG/software versions and command outcomes in docs/s4/environment.json. |
| 2026-11-28 | Added operation lock with no DB I/O under it, active-request reset/phase/maintenance barrier, ordered phase snapshots/peaks and drain-aware shutdown. Reused S3 private instrumentation unchanged. | 64 isolated unit tests +22 actual PostgreSQL/loopback HTTP integration tests; real table-lock concurrency, duplicate semantics and Docker stop/restart tested. No engine changes to make caller tests pass. |
| 2026-11-28 | Rejected deriving SQL counts from misses or presenting mocked DB tests as real integration. Collected pg_stat_statements query IDs/text/calls/rows and request-level SQL deltas in tiny parity cases. | Original LRU 6/5, two-hit 6/4, independent LFU 5/4 total/measured SELECTs; aabbaabb 2/8/2 total SELECTs. Failed SELECT limitations explicitly documented; no synthetic SQL log. |
| 2026-11-28 | First unit run found literal %2F rejected because installed TestClient double-decodes its decoded path. Changed HTTP key extraction to strict one-time decoding of raw URL, preserving identity. | unit_first.txt: 1 failed/60 passed. Retained regression for literal-percent/slash/Unicode/metacharacter keys, also checked via actual network/PostgreSQL. Expanded focused: 86 passed. No dependency upgrade or test warning suppression. |
| 2026-11-28 | Review preserved actual SELECT attempted/ok metadata across payload conversion and connection cleanup failures; added isolated cleanup regression. Added item no-snapshot and shrinking phase-peak checks. | Final full suite 579 passed, 1 existing-dependency deprecation warning, no skips/errors; S1–S3 regression source and dependency pins unchanged. |
| 2026-11-28 | Seeded and verified the same 6896-key union of both DB workloads. Ran fixed first32-per-phase subset for both policies (128 requests each), identical B=360473/content/prewarm/pool. | DEVELOPMENT_ONLY: SQL-side calls112/121, zero HTTP/DB errors; not research findings, full 12000-request parity, timed pilot or official DB matrix. Actual seed first inserted6896, repeated inserted0/verified6896. |
| 2026-11-28 | Updated README's obsolete status/setup commands as explicitly required by S4; retained scientific intro/comparison and historical S0.1 inventory. | Seven other normative artifact hashes unchanged; current README hash recorded as an authorized documentation update, not silently patched into the historical freeze manifest. |

Actual operational corrections: initial optional postgres:16-alpine alias inspection failed; pulled/pinned the requested explicit 16.15 digest. A cleanup-evidence Python -c wrapper failed on a nested PowerShell quote before any Docker action; corrected to a quote-free template and retained the excerpt. Final cleanup stopped only the owned API child/Compose PostgreSQL, retained the volume and credentials, and did not modify unrelated projects. No independent human QA/signoff, full HTTP benchmark driver, reproduction CLI, statistical evaluation, official experiment, main merge or S5 work claimed.

## S5 — serial HTTP execution and reproduction CLI

| Date (Asia/Saigon) | Actual Changed/Rejected entry | Evidence / disposition |
|---|---|---|
| 2026-11-28 | Implemented serial AsyncHTTPX replay against an owned one-worker service process, fixed persistent connection/timeouts/no retries, total request deadline, payload/header validation, boundary snapshots/PG statement counters and immutable failed/completed evidence. | Frozen public driver signature and v2 record fields retained. Raw request start/end includes body/integrity, excludes serialization; no simulated latency or p95 substitution. |
| 2026-11-28 | Added full paired seeded plan and prepare/smoke/reproduce CLI. Core retains360 SIM+20 DB/five repeats; small development and pilot profiles explicitly separate. S6 commands return3. | Core dry-run has380 unique identities/21.84M requests and creates no result root. Actual fresh preparation/import,15-file equivalence/reuse, invalid checksum rejection, real fixture smoke and two-run development execution passed. No full official matrix run. |
| 2026-11-28 | Reused S3 CSV/effective-budget validation with explicit internal DB layer; added optional storage/purpose/failure-preservation in S5 experiment context. Moved S4 seed-input function unchanged into package and retained old script export. | All existing579 tests/source policy semantics retained; S3 replay algorithm/counter/hot-set helpers unchanged. No reimplementation of cache algorithms, parser or workload generator. |
| 2026-11-28 | First sim smoke assumed counterexample.csv carried phase columns; actual frozen input has3 columns. First real smoke then exposed omitted ghost_reserve_bytes in tiny adapter. | Failed roots/logs retained. Explicit fixture-only2/2/2/2 adapter plus floor(B/10) fixed both; no shared fixture edits/minimum-budget adjustment. CLI real smoke6/6/5 original and2/8/2 counterexample SQL counts match S3. |
| 2026-11-28 | Added storage-envelope1 around unchanged scientific schema2, logical/stored SHA and record counts; read-to-EOF/CRC round-trip rejects truncation/corruption. Rejected downsampling/rounding or using summaries instead of logs. | Actual S3/S5 recompression and ZIP round-trips passed. Prompt's S3 “2.47GB uncompressed” was corrected: it was already gzip stored size. Estimated full stored2.496GB versus logical~51.7GB, no giant raw output committed. |
| 2026-11-28 | Full real PostgreSQL/HTTP parity:2 fractions×2 policies×12000 requests, exact outcomes/counters/bytes/peaks/hot set/windows and independent SELECT evidence. | Intermediate631 passed/348.20s; final after status guard632 passed/333.83s, one unchanged TestClient deprecation warning, no skips. Real CLI driver does not use TestClient; no dependency changes to hide the warning. Final four development cases48k HTTP requests, not official findings; earlier separate block preserved. |

Actual storage/runtime/command/failure evidence is in docs/s5. Source provenance honestly records S4 HEAD/dirty working tree plus exact S5 source hashes before the stage commit. No independent Hậu QA, final cross-run statistics/recovery/plots, official380-run execution, source-history rewrite, merge into main or S6 work claimed. README only gains verified operational commands/status; scientific definitions/config/schema remain unchanged.

S5 additional actual fix: review found a delegated status=failed return could be accepted by the orchestrator if no exception was raised. status_before_fix.txt actually failed (DID NOT RAISE,1.34s); explicit successful-status guard fixed it, status_after_fix.txt passed (1.07s). Full631/JUnit/parity/storage evidence and exact prior runner source are preserved as intermediate, not conflated with final code. A new full suite/real parity and new development execution validate the final source; no policy/scientific semantics changed.

Final S5 source validation:632 tests passed/333.83s; four fresh full parity cases pass; execution-02 completed both planned runs with scientific_verification=pending_S6. Final forecasts use only this source block: DB20~20.17min, S5 SIM including storage checks~44.92min (one-condition extrapolation), combined~65.09min plus preparation/other overhead, stored~2.50GB. Initial forecasts/logs remain separately labeled. No favorable attempt selection or cross-version pooling.


## S6 — evaluation and evidence verification

| Date (Asia/Saigon) | Actual Changed/Rejected entry | Evidence / disposition |
|---|---|---|
| 2026-11-28 | Added independent streaming artifact/request/boundary audit, frozen coverage enumeration, repeat statistics, paired differences, matched-control recovery, CSV/claims/Markdown and headless PNG/SVG. | Reader imports no producer replay/policy/verifier. Nearest rank is per run; Type 7 IQR is explicitly selected before official results. Baseline 632 passed. |
| 2026-11-28 | Rejected trusting resealed summaries: corruption tests update hashes/receipts while tampering request outcomes, phase counts/counters/peaks, timings/windows, metrics and provenance. | Actual rejection records retained in pytest evidence and compact docs/s6 audit. No official results or human QA claim. |
| 2026-11-28 | Replaced the three S5 stub-specific assertions for S6 commands with missing-evidence nonzero checks, preserving their parametrized cases. | S6 expressly implements those commands; obsolete “not implemented” text is no longer a valid success criterion. Other baseline test source remains unchanged. |
| 2026-11-28 | Initial reader check incorrectly sorted the selected hot-key list lexically after frequency selection; actual S5 artifact keeps frequency/key ranking order. | First development check failed “hot set selection”; corrected evaluator ordering to the frozen rule. No producer evidence or expected cache outcome was changed. |
| 2026-11-28 | Kept DB n=1 historical parity block separate from new twenty-run SIM development source epoch. Rejected fabricating five repeats by copying files, recovery from pre-average, or an invented historical machine session ID. | Predetermined s00/s25 primary c05 pair/five genuine SIM repeats; historical imports labeled development and measured as duplicates. |
| 2026-11-28 | Completed aggregate/verify/plots CLI and reproduction evaluation receipt, retaining raw S5 execution marker semantics. Added scope-aware figures and honest missing/zero-baseline/censored reasons. | Development figures are watermarked; official core default rejects development. No scientific configuration, schema, policy, workload or main change. |
| 2026-11-28 | Rechecked GitHub object/repository/push limits and measured lossless level-9 gzip alternatives without replacing canonical logs. | Push cap 2GiB; propose per-run public Git evidence, bounded fast-forward batches, ZIP64 including .git and raw. No existing evidence deleted or private/paid storage dependency. |

Actual test/CLI/storage outcomes and limitations are recorded in S6_REPORT.md and docs/s6. Hash integrity is not authentication; historical CPU/RSS and DB internal memory peaks cannot be independently remeasured. No fabricated defect, official finding, S7 candidate freeze or independent teammate signoff is implied.


S6 publication checks: all three original S3 development bundles passed the independent legacy reader. Four full historical DB runs (6,180,161 raw bytes) are published as an explicit development collection; a fresh clone can verify them without a live DB. They are copied historical executions, not extra repeats. The final-source focused suite passed81 cases; full regression reached690 with the original deprecation warning. Publication review found Matplotlib SVG path-data trailing whitespace; only newly generated publication SVG copies were whitespace-normalized, then staged diff checks passed. Raw bundles and numeric mappings were unchanged. The test-edit helper's actual missing-UTF-8 failure was corrected explicitly; no application defect was inferred.

S6 final locked-source closure:690 passed in574.23s, one existing deprecation warning, zero failures/errors/skips. Final ordinary development reproduction completed in113.12s with real PostgreSQL and40 figures; aggregate/verify/plots CLI succeeded on the public four-run development collection, and default core verification rejected it. No official matrix or S7 work.


## S7 — final integration and release candidate

Tools actually used: Codex with PowerShell/Python, pytest, Git, Docker Compose, isolated pip, standard zipfile/gzip/hashlib and official GitHub/Docker documentation. No generated benchmark media or independent teammate QA.

Changed: added the exact eight-run matched-control pilot as a separate operational profile, preserving legacy7/core380 and frozen scientific config; corrected fresh-clone ordering and project/port/volume isolation; used sys.executable in real-test bootstrap; refreshed stale operational metadata. Actual new-profile tests failed before the fix and passed afterward (docs/s7/pilot_before.txt, pilot_after.xml). Independent new venv/public-index installation, own online data acquisition and isolated DB smoke/development evidence are recorded separately from later clean-commit pilot.

Rejected: relabeling the seven-run pilot as eight, changing core repeats/scenarios, using old .venv/generated inputs/DB state, deleting old volumes, hiding deprecation by upgrading pins, interpreting pilot as official findings, and reusing Hậu's old repository.

Actual AI error: first full-test harness did not create the parent for --basetemp;423 tests passed and267 errored at setup. Retained baseline_initial_failure logs; corrected parent creation and reran. Initial shell preflight accidentally ran Git from the workspace parent and a Kit print used a non-UTF8 console; both were corrected without modifying scientific artifacts. No invented application defect or human approval.

S7 closure: source suite692 passed/619.56s; independent clean integrated commit0ede4621b0df8d2b042706fe6dc742c97f7bbc52 passed692/571.73s, zero skipped,26 dedicated real integration cases and27 preserved corruption rejections. Exact8-run clean-source pilot passed,48000 DB request outcomes match the simulator, complete public raw/evaluation evidence retained. Final commit changes only report documentation/evidence; executable-source fingerprint and tested SHA are recorded. Linux NOT RUN; official380 matrix and Hậu independent QA remain pending.

S7 supplemental handoff: primary repository retains all source/docs and compact fresh-clone evidence. Verified2455 fresh-data files by SHA256 and preserved temporary stash/history in a verified local-only Git bundle before attempting cleanup. Automatic tool policy rejected exact-path recursive removal (blocked by policy); no alternate deletion, resource deletion or RC tag movement attempted. Both temporary folders remain; primary repository is the final working directory.

## F1.2 · evaluation integrity and real environment

Codex used PowerShell, Git, CPython/pytest, Docker Compose, PostgreSQL/psql, Uvicorn/httpx and the integrated review artifacts. Docker already answered at entry, so no restart or repair was forced. Changes cover all recovery-claim categories and separate raw, completed and official scopes. Rejected applying reviewer patches verbatim, accepting a legacy receipt as current, editing original pilot evidence and weakening the real SQL or HTTP test gates.

Actual AI mistake during the plotting refactor: verification expected recovery figure groups in raw table insertion order while the renderer emitted sorted groups. The first scratch regeneration failed. Comparing figure point order isolated the mismatch. The fix uses the same sorted grouping while verifier reconstruction checks all plotted rows. A new scratch root passed and the failed root remains retained. Evidence is under docs/qa/evidence/f1_2/regenerate*.txt.

The first full-suite attempt also hit a real PostgreSQL statement timeout during a seed COPY while verification processes ran. The event and failed artifact were retained. The concurrent workload is a potential contributor, not a proven root cause. The retry isolates the database suite from the verification probes without changing timeout or scientific settings.

## F1.3 technical QA

Công used PowerShell, Git, exact locked Python, pytest, Docker/WSL, local PostgreSQL and real Uvicorn/HTTP. The original H01–H45 matrix was available in the owner prompt. Rejected stopping the shared Engine, increasing the production timeout, and equating RSS with logical B. A process-only missing-pipe probe showed the generic diagnostic and verified the staged guidance. SQL-side fault injection reproduced COPY timeout and rollback without changing the experiment.

Actual harness mistake. The first startup-failure QA case used the thread-based service test helper. Uvicorn correctly emitted its startup SystemExit, but pytest warned about the uncaught thread exception. The corrected test runs the actual launcher in a subprocess and checks its exit/status. The targeted runs are retained in docs/qa/evidence/f1_3. An initial shell command to write reports was also rejected by the tool parser because its Markdown quoting conflicted with the tool's string syntax. It wrote no files and the corrected command was used.

## F1.4 independent scientific validation

Used integrated Thịnh reviewer scripts with explicit attribution, independent CSV/reference models, handwritten Fraction/statistical fixtures, real pytest/PG/HTTP, visual inspection and primary-source browsing. Preserved 86 original reviewer cases while adapting package imports, pilot path and legacy verification stage. Rejected storage-driven scope reduction and unsupported TinyLFU/S3-FIFO equivalence.

Actual owner-test mistakes included requiring control lineage for non-recovery ordinary metrics and initially assuming a one-scan example would favor Two-hit. The independent oracle showed equal outcomes. The neutral outcome is retained and explained rather than changing the scientific matrix. Source fixtures and original reviewer files remain unchanged. An old S3-FIFO PDF URL was inaccessible; the accessible institutional primary abstract was used with that limitation recorded.

F1.4 closure executed874 tests/763.83s, zero skipped and one existing warning. All86 adapted independent nodes passed, complete F1.3 pilot raw was checked against its142-file manifest, and all142 historical RC1 hashes were rechecked. No scientific producer changed. Permanent research-quality constraint recorded in publication and final acceptance plans.

## F1.5 clean-clone acceptance

Codex used a fresh public HTTPS clone, locked Python, newly downloaded inputs, isolated PostgreSQL volumes, actual HTTP replay and the maintained independent reviewer oracles. The first pilot provided regression input. The initial console paths put untracked files in the checkout, and a progress update incorrectly called that receipt clean. The receipt correctly recorded a dirty tree. The log files were moved to ignored storage, and after the required suite and smoke the final pilot started in a clean checkout with a separate new volume. Both pilot identities are preserved.

The first evidence collector compared reviewer directories to RC1, which predates reviewer integration. The check was corrected to compare each contribution with its integrated reviewer commit. Frozen scientific paths were compared directly with RC1. The documentation audit replaced the old Git-visible official output path with ignored staging after confirming how the official clean evaluator guard works. The official matrix was represented by two matching dry-runs only.

## F2 source freeze

Codex audited F1.5 evidence, release ancestry, unchanged source and pinned inputs. F2 used dry-run only for the official command, with a separate PostgreSQL project for seed and prewarm. The first audit helper looked for matched-control IDs in descriptor rows. Those IDs are companion evidence from the prepared-input verifier. The corrected check verifies companion mappings, hashes and budget pairing and reruns successfully. Production and test source were unchanged. Publication approval remains pending.

## F2.2 research dashboard

Codex implemented and reviewed the local dashboard with Chrome DevTools, the maintained fixture expectations and real isolated PostgreSQL and HTTP. The UI uses the actual Python policies and CLI, and reads existing verified statistics. A JavaScript policy model, client-side replacement statistics and an official execution control were ruled out. The dashboard protects the original result inventory and creates a detached worktree of the frozen release for CLI jobs.

The first browser run allowed only 20 seconds for the isolated service to become healthy. The service started after that deadline, so the harness was corrected to allow startup time and report any visible error. A guide assertion also needed to accept the actual uppercase styling. The first dashboard-operated pilot completed but inherited four fixture rows in the same demo volume. Fresh projects and ports now separate live fixtures, smoke, development runs and the eight-run pilot. The original attempts and cancellation receipts were retained locally. Production code, research tests and the official dependency lock were untouched.

## F2.3 reproduction and data guidance

Codex reviewed the tagged CLI, release manifest, frozen plan, Docker setup, and the local Research Kit checklist. The README separates the current dashboard checkout, optional archive and immutable measurement tag. The launcher delegates replay and evaluation to the tagged CLI and checks its official receipts. A redundant full verifier pass was omitted from the launcher after identifying the CLI's existing official evaluation and artifact checks.

During source review, the launcher cleanup initially could clear inherited process variables after an early exit before capturing their values. Cleanup now restores variables only after an environment snapshot. Static checks parsed the PowerShell script and examples, checked embedded Python syntax, verified tag and plan pins against release evidence, and checked documentation paths. The launcher, benchmark, pilot and research tests were not executed in this stage.

## F2.4 final integration and independent handoffs

Codex reviewed PR #3, the frozen paths, the launcher call chain, the owner's ignore delta and the SonarCloud report. The unanchored `data.zip` rule also applied inside `results/`. The rule was preserved and a publication exception added. The prior `*.log` rule is addressed in the delivery procedure by copying the separate console log as text. Dashboard work addresses the flagged origin comparison and frontend reliability warnings without changing the frozen measurement source. The handoff assigns the canonical CLI run to Thịnh, launcher reproduction to Hậu and integration and result acceptance to Công. Both full executions remain on hold, and the procedures preserve separate machine samples and branches.

## F2.5 supplementary visualizations

Codex audited the frozen chart mappings and inspected rendered development and pilot charts. The first strict table-verification pass failed for historical bundles because the current serializer and lineage differ. The supplementary reader verifies raw evidence and compares the legacy numerical inputs, then attaches recomputed recovery lineage. The first Chrome capture exposed a literal null below charts without a recovery outcome. The optional node is now omitted and the browser walk-through checks this state. The archive link supplied by Công was added to the README while its checksum remains pending. See the visualization audit for scope and test evidence.

The final audit found a SonarCloud JSON response warning and a recovery selector that hid all-censored metrics. JSON now escapes HTML delimiters with value-preserving Unicode escapes, covered by a decoded-value regression. Recovery requests remain selectable with zero recovered observations. The final targeted suite passed 24 tests and Chrome validated the dashboard and PNG download. File links and the reproduction launcher parsed successfully. The local data.zip cannot be identified as the exact uploaded bytes, so its publication checksum remains pending.
