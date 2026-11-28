# S7 — final integration, real pilot and release candidate

Công's developer integration,2026-11-28 (Asia/Saigon). Independent Hậu QA, official measurements and final Thịnh deliverables remain pending. Technical release acceptance: GO. Final fresh-clone full suite and all technical checks passed; final delivery records the post-push Git/tag equality.

## 1. Starting SHA

`88a92dd73cde6aa952f824354d8bf376835f0adb`, feat/research-core, synchronized with origin and initially clean. Main/origin main `70fa2f0452de932a786d9eeeb71fe71dceb4acbf`. Fetch and all nine prior stage ancestry checks passed (preflight.json). No Hậu G0 repository used. Research Kit V4 ZIP and workspace sources were read; no newer authenticated Classroom brief was available.

## 2. Tested source and final release identity

Measured clean source candidate: `b64cc59250748c1524e519329b2d219ac9036bac`. Integrated source/evidence commit verified by the final fresh-clone full suite: `0ede4621b0df8d2b042706fe6dc742c97f7bbc52`. Executable/dependency/scientific source is identical between these commits; the latter adds pilot/report evidence and runtime guidance. Final release is the report-only closure commit, resolved exactly by `git rev-parse seminar-rc1^{commit}`; its literal SHA and remote main/tag equality are recorded in the final delivery. A commit cannot embed its own SHA. Final closure verifies differences from tested SHA are report documentation/evidence only and records a source fingerprint.

## 3. Files created/changed

Source fix: measure/cli.py, planning.py, runner.py, verify.py, pyproject description, portable interpreter bootstrap in tests/test_service_integration.py. Added two tests in test_release_integration.py and three QA helpers: check_pilot_parity.py, audit_release_storage.py, review_release.py. README, BENCHMARK, EVALUATION, AI-LOG, CONTRIBUTIONS and CORE_HANDOFF/QA_RUNBOOK/RESEARCH_HANDOFF updated/created; Kit video runbooks copied under docs/research-kit/v4. Complete small pilot at results/pilot/s7-rc1; compact command/audit/test evidence in docs/s7. .gitignore excludes local S7 working artifacts. All cache/data/DB/HTTP/driver producer modules, dependency pins, data index/manifests, frozen scientific config/schema and fixtures unchanged.

## 4. Integration audit findings

See integration_audit.json. High S7 readiness gap: existing seven-run pilot lacks SIM zero-scan controls required here. Fixed via additive eight-run pilot-paired profile; legacy7 and core380 remain unchanged. Medium documentation gap: fresh-clone input/test ordering and isolated Compose volume/password procedure missing; README now gives explicit steps, executed in a new clone. Medium portability audit: Windows-only test bootstrap executable replaced by sys.executable; Linux execution is not claimed. Low: stale S0 package description and S6-pending orchestration wording refreshed. No unresolved Critical/High technical finding. One shared production policy factory, frozen public APIs/schema versions and complete real pipeline; no fake implementation/test module import in production replay. Fixture files are explicitly required repository resources, not hidden external services. Bounded startup readiness catches RequestError then fails at deadline; workload exceptions are preserved/nonzero, never silently reported success.

## 5. Actual defects and fixes

New matched-control pilot tests failed before implementation (pilot_before.txt), then25 pilot/CLI cases passed. No policy/SQL/workload algorithm was changed to improve outcomes. An actual AI harness error omitted basetemp's parent:423 passed/267 setup errors, retained in baseline_initial_failure.*; created owned parent and reran the complete suite. This was not an application correctness failure. UTF-8 console/workdir corrections and whitespace-only publication normalization are distinguished from source defects. Full initial XML remains locally retained unmodified; published trace formatting preserves its test/error attributes.

## 6. Full pytest count

Source integration suite: **692 passed/619.56s**, one existing deprecation warning, zero failures/errors/skips (source_full.xml/txt). All690 prior cases retained; only their test-bootstrap interpreter selection changed, no test case/assertion removed. Two additional S7 cases verify8-run controls/pairs and read-only pilot dry-run while retaining380/7 existing plan counts. Final independent fresh clone at clean integrated commit: **692 passed/571.73s**, one unchanged warning, zero failures/errors/skips; wrapper elapsed573.35s (final_fresh.xml/txt/command.json). Dedicated real suites:22 service +4 benchmark integration; all27 corruption attacks rejected (rejections.json).

## 7. Real integration tests

Required real suites include22 service/PostgreSQL integration cases and4 full12000-request simulator/HTTP/PostgreSQL cases:26 dedicated real integration cases, no skips or mock DB substitutions. Driver/CLI/evaluation,27 corruption rejections, randomized policy oracle, original fixture/counterexample and plots run in the full suite. Tests may perform their own QA-only live requests; they are not official measurements. Dependency consistency PASS; unchanged Starlette TestClient/httpx deprecation is limited to in-process unit transport imports. Real Uvicorn/network replay passes; pins are not upgraded or warnings hidden.

## 8. Fresh-clone execution

Independent --no-local clone, no Git object alternates, a brand-new venv and pip --isolated public-index installation of all pinned dependencies. Asserted imports/sys.prefix belong to the clone. No original .venv/raw inputs/workloads/.env/application cache reused. Online acquisition verified the two8MiB pinned prefixes/documents, independent workload audit passed, Docker health/init/smoke/core dry-run and newly executed two-run development fixture passed:13 logged commands/190.85s excluding initial venv/dependency installation. The first setup used a reviewed working candidate overlay; it was preserved in the clone's own stash, then the clone checked out clean measured commit `b64cc59250748c1524e519329b2d219ac9036bac` before the real pilot. Final suite runs on clean integrated `0ede4621b0df8d2b042706fe6dc742c97f7bbc52`. Origin was reset to the public URL. Initial/final source states are not conflated. Actual shell environment project/port is documented; no global password override was present. Anonymous public-tag visibility is verified at publication closure.

## 9. Windows/Linux status

Windows/Python3.12.5 tested in original and independent fresh environments. Linux Python: **NOT RUN**; only Docker Desktop WSL appliance was present, no general pinned Linux Python QA environment installed. Actual PostgreSQL runs in its pinned Linux container, which is not evidence of Linux Python compatibility. Paths/LF/UTF-8/gzip are audited and test bootstrap is portable, but Hậu must execute Linux setup/tests/networking if that platform is relevant.

## 10. Fixture and counterexample

Real smoke6/6 passed: original LRU/Two-hit/LFU total SELECTs6/6/5 (measured5/4/4), counterexample aabbaabb2/8/2. Tiny fixture budgets remain explicit test overrides; no fake core descriptor. Actual real-service/full parity regressions remain in the full suite. These correctness counts are not research findings.

## 11. Real pilot coverage

8 actual runs, cluster052/c05/f0+f25/LRU+Two-hit/repeat1 in SIM and DB. Four60000-request SIM and four12000-request DB workloads:288000 total requests. Measured50000/SIM and10000/DB exclude warmup; warmup state/counters retained. Purpose=pilot, DEVELOPMENT ONLY figures; no pilot row becomes official evidence. Immutable prepublished plan, source/dependencies/config/workload identity and receipts are linked. Public copies preserve all raw bytes and are not new independent executions.

## 12. Actual runtime

One-command pilot377.2945s (6.29min), including preparation/8 executions/aggregation/figures/verification. Raw operational receipt intervals: SIM30.825595s total, DB264.578661s total; these are UTC operational intervals, not client latency. Parity helper5.09s; optional aggregate86.75s, verify42.39s, ZIP audit5.82s separately. Source S5~65min estimated execution only. Current limited-pilot projection: core execution4097.20s (68.29min) +three reader passes4777.60s (79.63min) ≈147.91min before other overhead. Budget3–4h on a comparable idle host and validate on Hậu's host; no timing coverage of other traces/capacities/LFU, no confidence interval. Reproduce already aggregates/verifies: manual aggregate (4 passes)/verify CLI (2 passes) are optional expensive re-audits, not mandatory repeat work.

## 13. Simulator–HTTP parity

check_pilot_parity.py compares all48000 actual DB requests against four DB-length fixture adapters through the same S3/S1 engine: seq/phase/key/size/scan/hit, HTTP200/SELECT flags, snapshots, windows and phase counters/bytes/peaks match. The adapters are FIXTURE_ONLY models, not core SIM descriptors or four additional pilot executions. No HTTP latency parity is asserted. Actual body integrity and PostgreSQL statement deltas are independently audited by the raw verifier.

## 14. Integrity

All8 runs verify schema2/storage1, stored/logical SHA256, bytes/records, gzip EOF/CRC, workload identity, source/base/config, plan/receipts and boundary consistency. Public copy independently verified with development scope. Default core verification returns1 for pilot as required. Copying/trimming publication-only SVG/terminal formatting changes no raw measurement bytes. All raw attempts/data retained; no request sampling, summaries replacing logs, source downloads or plaintext/compressed duplicates committed. Hash integrity is not cryptographic execution/hardware attestation.

## 15. Core CLI readiness

Actually executed: isolated pip/setup/imports, prepare (online), input checksum audit, health/init, real smoke, core dry-run380, fresh development2-run reproduction, clean pilot8-run reproduction, aggregate, verify, strict-scope negative and safe shutdown. Core full reproduce is **code/dry-run audited only**, never executed in S7. measure.runner performs prepare→immutable plan→shared-policy replay/real DB→raw receipts→aggregate→plots→independent verify→evaluation receipt. No required hidden manual data-copy step; README explicitly prepares before tests and creates the fresh optional shared QA fixture instead of reusing old developer results.

## 16. Evaluation, figures and claims

Pilot exports all frozen filenames and per-run/phase/paired/recovery CSVs, Markdown tables, verification.json,40 PNG/SVG files across10 families/two layers and plot_data mappings. Claims trace numeric observations/paired changes/recovery counts via source run paths/method/unit/n/spread/summary rows. All pilot groups n1, no five-repeat claim. Corresponding controls and censor/unavailable logic work; all-censored/zero-control/baseline-zero/statistical edge cases remain oracle-tested. Unfavorable/neutral observations retained. REPORT.md/final scientific interpretation are not authored for Thịnh.

## 17. Scientific fairness

fairness.json checks one host/session and clean immutable source; same workload SHA/B/config/seed/phases per pair,1024B payload, source/instrumentation, concurrency1, no workload retries/synthetic latency/future policy information. Fresh pilot project cachepol-s7-pilot-b64cc592 on55438 uses a newly asserted absent volume; exactly6896 workload-union rows, identical prewarm digest before all4 DB runs, no prior QA extras. Original development and fresh QA PostgreSQL were stopped first. Two-hit reserves ghost within totalB, not extra memory; warmup excluded from totals but retained in state. Modeled versus actual reads, logical versus RSS, serial latency versus production concurrency remain distinct. LFU supplementary in core, intentionally absent from the requested primary pilot. No outcome-dependent tuning or cherry-picking.

## 18. Actual storage and required disk

SIM pilot:28103398B stored,530362145B logical,26434331B gzip,1669067B sidecars. DB:6189780B stored,37054058B logical,5034391B gzip,1155389B sidecars. Total raw34293178B stored/567416203B logical. Largest raw file5394522B. One equal public raw copy adds34293178B; original fresh raw/model/test evidence retained. No full uncompressed JSONL copy is kept. ZIP prototype60873368B/620 members includes.git and complete pilot, excludes.env/.venv; all member SHA/CRC round trips passed. Host free-space monitor1024 samples/.5s: peak observed delta124178432B, minimum85831540736B free during pilot/parity/evaluation/ZIP; this host-wide delta includes OS activity and excludes later publication copies/final QA, not precise filesystem allocation attribution. Exact Git/temp/duplicate census is linked in storage.json and publication_census.json. Minimum20GB free for one official run/Git/ZIP/temporary workspace, recommend30GB for another complete independent clone/run and failure retention; do not expand~50GB logical logs simultaneously.

## 19. Repository/ZIP estimate

S5's2496002725B (~2.50GB) is **already gzip1 stored**, not uncompressed data awaiting compression. New four-primary-case/layer projection2560254720B (~2.56GB) is a narrow updated estimate, not full380-run measurement. Canonical compression unchanged; S6 level9 trials were lossless alternatives, not an assumed full-matrix optimization. Native Git content addressing can share identical scientific blobs while retaining every independent run path/receipt; no pipeline dedup removes provenance. Conservatively allow~2.6GB Git objects and~5.2GB final ZIP including.git+raw+overhead; actual Git pack may be much smaller. Pilot ZIP is a tested packaging prototype, not a final submission archive.

## 20. Publication/submission strategy

Official GitHub documents checked2026-11-28: warning>50MiB, regular Git block>100MiB, repository ideally<1GB/strongly<5GB, one push maximum2GiB. Sources: https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github and https://docs.github.com/en/get-started/using-git/troubleshooting-the-2-gb-push-limit . Use complete per-run gzip+logical/stored hashes under public results, conservative<512MiB ordinary fast-forward evidence batches, preflight file/pack sizes before publication, no force/history rewrite/private Drive/paid LFS/scope reduction. Final ZIP64 includes.git and all claimed raw; git archive alone is insufficient. Classroom upload limit/latest announcement **NOT VERIFIED** (only supplied Kit/rubric summary available); human confirmation before final submission is required. This is technical RC/public evidence readiness, not certification of final course submission. Hosting constraints do not justify deleting evidence or trimming matrix/repeats.

## 21. Handoffs

README, CONTRIBUTIONS.md, docs/CORE_HANDOFF.md, QA_RUNBOOK.md, RESEARCH_HANDOFF.md; V4 VIDEO_AI_BRIEF/VIDEO_SCRIPT/REPORT_RUNBOOK under docs/research-kit/v4. Hậu must actually run API/PG and independent QA, report findings, retest Công's fixes, then execute official matrix on designated frozen host. Thịnh receives mechanisms/hypotheses/design/metrics/threats, not invented findings:≤3-page REPORT first-line repo URL,≤8-minute official video, all3 members speak, actual measurement/log and every headline traceable to verified raw. No final report/slides/video/FB/human submission created.

## 22. AI-LOG

Actual tools/Changed/Rejected and failure paths recorded. Rejected reuse of old venv/inputs/volumes, relabeling legacy7 as8, arbitrary pin updates, scope reduction and pilot-as-official claims. Real AI harness error and recovery evidence retained; no fabricated AI error or teammate signoff. No cache-policy defect was found or manufactured; readiness/portability/documentation gaps are identified accurately.

## 23. Acceptance gate

1. Full final-source pytest:692 PASS.
2. Real PostgreSQL integration:26 dedicated cases PASS.
3. Independent fresh setup/new venv/new data/new DB PASS.
4. Original fixture/counterexample PASS.
5. Core dry-run380 PASS.
6. Real eight-run pilot PASS.
7. All raw/public evidence integrity PASS.
8. Evaluation/plots/claims PASS.
9. Scientific fairness PASS.
10. Executed README reproduction PASS.
11. Public Git and lossless ZIP prototype feasible; bounded-batch full-run publication plan documented; Classroom limit remains unverified.
12. Hậu/Thịnh handoffs complete.
13. Zero unresolved Critical/High technical blockers.
14. Clean tree/remote synchronization is enforced immediately after report commit, before main fast-forward; post-push exact SHA/tag confirmation accompanies final delivery.

Evidence: docs/s7/final_fresh*, source_full*, fresh_commands.json, pilot_commands.json, pilot-parity.json, fairness.json, storage.json, history_security.json and release_source_identity.json. Required skipped tests:0. Gate14 is transactionally completed at publication, not inferred from a pending dirty report.

## 24. Commit/push/merge

Source fix `b64cc59250748c1524e519329b2d219ac9036bac` follows relevant passing tests. Integrated pilot evidence `0ede4621b0df8d2b042706fe6dc742c97f7bbc52` follows actual real pilot/parity/evaluation. Final report-only commit follows fresh-clone full suite; no implementation/config/dependency edits after that test. Ordinary feature push, conditional authorized main fast-forward and push, clean tree/source/ancestry/remote equality are verified at final delivery. If main diverges, stop; no conflict resolution/force/rebase/history rewrite. Earlier stages and all new meaningful commits retained.

## 25. RC tag

Annotated **seminar-rc1**, exact released commit resolved via `git rev-parse seminar-rc1^{commit}`; compare `git ls-remote origin refs/heads/main refs/tags/seminar-rc1 refs/tags/seminar-rc1^{}`. Literal release SHA, tag object/peeled SHA, remote main/feature equality and final working branch/tree are reported after publication. No final submission tag; existing RC tags must never move. Subsequent bugs need a new fix/RC tag.

## 26. Limits/blockers

No independent Hậu QA or full official measurement performed. Human preregistration/designated-host signoff remains before official execution. Linux Python and authenticated current Classroom/upload limit are not verified. One-host n1 pilot cannot support final performance recommendations or other trace/capacity/LFU timing guarantees. CPU/RSS and DB interior peaks retain producer-observation limits; no hardware attestation. Global disk monitor is approximate; exact final full-matrix pack/ZIP awaits actual outputs. QA and official projects must remain isolated; no automatic resume. Final submission readiness remains with the team after official results, upload-limit confirmation and package/link review.

## 27. Verdict

**GO — technical release candidate for independent QA.** Final clean-source692-test suite, real isolated pilot, matched-control parity/integrity/evaluation, storage/publication prototype and handoffs pass. No technical/public-Git publication blocker remains. Official benchmarking still requires Hậu's independent QA and host signoff. Linux remains NOT RUN; the team must verify the current Classroom upload limit before final submission. These pending external/next-owner tasks are not reported as completed.

Stop at S7. No full official benchmark, final REPORT.md, independent teammate signoff or final submission is implied.

S7 supplemental repository-ownership/cleanup closure: all edits, tests added to source, commits, pushes, main fast-forward and RC tag creation were performed in the primary seminar-cache-pollution repository. The temporary clone only consumed synchronized candidate versions and generated independent test artifacts. Both clone worktrees were clean and their full tracked Git trees already exist in primary history. A verified Git bundle preserves the temporary candidate stash/history; all2455 fresh data files (483290942B) were copied and SHA256-verified into primary Git-ignored data/s7-development/fresh-clone-retained. No important source, document or evidence remains solely in a temporary clone. Public compact prepared-input/anonymous-clone/retention evidence is in docs/s7/cleanup_handoff.json and fresh_prepared_audit.json. Exact-path recursive cleanup was rejected by automatic tool policy (blocked by policy); both clones remain, no alternate deletion attempted. No database volume was removed or changed. Docker daemon was unavailable during cleanup; prior shutdown evidence remains unchanged. Current directory is the primary repository. The supplemental documentation commit follows the original RC and must not move seminar-rc1; executable source remains identical to the full-tested commit.
