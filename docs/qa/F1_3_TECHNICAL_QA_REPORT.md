# F1.3 technical QA report

Started from clean synchronized branch fix/rc1-qa-findings at 0bf58263030b4b7a1d48be6029bc4930e5be69c0. The earlier F1.2 implementation is eb8733ac636aeef629b2c5732744be35b74c24db. Both reviewer heads are ancestors. Main is protected at 1702241aaeb4f839ea8be7bf2d3b1bee9686c18d. seminar-rc1 is protected at 132ccb00fdb5b8e23de74c6311f6d23aada715b0. The validated code and tests were committed at aa0371841ac0d928dfb73be28e2c49622e575022. They ran as a fingerprinted working tree based on 0bf5826. The final response records the pushed report commit. Executable fingerprints prove equivalence between tested working files and final committed source. [Identity](evidence/f1_3/identity.json) · [Tested source](evidence/f1_3/tested-source.json)

## Environment and runtime

The authoritative workspace contains a fresh CPython 3.12.5 virtual environment and freshly downloaded input root, both with spaces in their paths. Locked install, editable imports, pip check, publisher prefixes, normalization and 26 descriptors/10 workload checksum audit succeeded. Repeating preparation offline reproduces the exact repository manifest, index and workload hashes. Docker client/server 29.6.1, desktop-linux, WSL2 and Compose v5.3.0 were available. The two project/port pairs were cachepol-f13-runtime/55440 and cachepol-f13-pilot/55441. Pilot had a new independent volume. Real PostgreSQL 16.15 and Uvicorn served actual requests. Both owned containers were stopped after their checks and their volumes were retained. [Environment](evidence/f1_3/environment.json) · [Fresh setup](evidence/f1_3/fresh-environment.json) · [Prepared audit](evidence/f1_3/prepared.json)

F13-01 confirmed a diagnostic defect when the Engine pipe is missing. A process-scoped nonexistent pipe reproduced the old generic failure and new stage-specific guidance, without stopping the shared Engine. The historical pipe disappearance remains ROOT_CAUSE_UNKNOWN. F13-02 reproduced the server COPY cancellation mechanism with SQLSTATE 57014, verified zero partial rows and successful deterministic seed/reseed of 3,000 keys. The historical 3-second deadline overrun has no established trigger beyond the server statement timeout. See [runtime report](RUNTIME_RELIABILITY_REPORT.md) and [findings](FINDINGS_REGISTER.md).

## Fresh execution and coverage

**773 tests passed in 643.22 seconds**, zero failures/errors/skips. The only warning is the existing Starlette TestClient deprecation. Counts include 22 existing real service/PG tests, four full DB parity cases and 21 new F1.3 cases. The 27 deliberate raw-corruption rejection cases all passed. See [full JUnit](evidence/f1_3/full-junit.xml), [test log](evidence/f1_3/full-pytest.txt), and [counts and recorded test properties](evidence/f1_3/full-summary.json).

The ledger uses all 45 original definitions from the supplied matrix. It records each meaningful subcase and the test selector or exact command artifact that covers it. The original reviewer submissions retain their attribution. The former reconstructed technical ledger is preserved in commit 0bf5826 and as referenced by F1.2. F1.2 immutable pilot checksums and raw inputs were used for integrity comparison or corruption fixtures. Test executions against them are fresh F1.3 executions, not fresh measurements from those raw bundles. The F1.2 counts are historical and excluded from the current totals. [H01–H45 ledger](TECHNICAL_QA_LEDGER.csv)

| Priority | Original groups | Outcome |
| --- | ---: | --- |
| P0 | 34 | 34 PASS_EXECUTED_F1_3 |
| P1 | 9 | 9 PASS_EXECUTED_F1_3 |
| P2 | 2 | H43 NOT_RUN, H44 NOT_COMPARABLE |

The complete ledger has 104 rows including the original group definitions.

Fresh end-to-end smoke covered all three policies. Original-fixture totals were 6/6/5 actual SELECTs with 5/4/4 measured. Counterexample totals were 2/8/2. Independent byte checks validate all 6,896 actual workload keys through SQL and a SHA-256 payload oracle. Parameterized SQL, real encoding, missing rows, erroneous/terminated/canceled SELECTs, startup failures, pool exhaustion, reuse and actual outage/restart were exercised. Real barriers cover concurrent same/different-key requests, mixed hits and misses, multiple resets, duplicate completions, client timeouts, generation isolation and shutdown while a SELECT is active. The application counts attempts. PostgreSQL statement statistics count completed invocations, including zero-row results. Admin/prewarm/health and seed operations are outside the application SELECT count. [Smoke](evidence/f1_3/smoke.json) · [PostgreSQL faults](evidence/f1_3/postgres-faults.json)

The maintained 21 new technical cases cover stage-specific Docker guidance, actual PostgreSQL rollback and SELECT failures, real service and pool lifecycle, client timeout and reset, 90,000 bounded policy operations, actual interrupted SIM/HTTP/gzip paths, and acquisition timeout cleanup/import. Bounded observations report RSS/CPU independently from logical B. Verification rejects missing completion markers, incompatible or reused attempt roots, raw/evidence corruption and stale or missing derived data. F1.2's independent evaluation regressions are part of the new full execution. No test skips on mandatory integration. Original failed or historical roots remain preserved.

## Eight-run QA pilot

**Eight runs and 288,000 decisions passed** in 481.28 seconds. The actual DB-length parity check covered 48,000 requests with zero discrepancies. The fresh pilot independently verified 64 recovery claim references, 40 figure files and 57 version 2 inventory entries.

The pilot uses 0/25% scan, cluster052, C05, LRU and Two-hit, one repeat per condition in each layer. SIM has 60,000 decisions per run and DB has 12,000. All four DB cases were compared request-by-request against SIM using the identical DB workload descriptors and phase structure. Matching includes outcome, timing boundary accounting, logical memory/phase peaks, raw counters and independent SQL without asserting HTTP latency parity. All four DB starts have the same prewarm content and empty cache. Raw verification and v2 completed verification pass as development and official publication scope rejects pilot. Re-evaluation on a separate raw copy checks stable canonical tables and plot mapping. [Parity](evidence/f1_3/parity.json) · [Pilot and receipts](evidence/f1_3/pilot-summary.json) · [Full inventory](evidence/f1_3/pilot-inventory.json)

## Scientific and publication scope

The protected research config and canonical data, cache policy implementations, measurement and recovery definitions, original review folders and all 142 original pilot file hashes remain intact. Core dry-run confirmed 360 SIM + 20 DB, five repeats and zero official runs executed. The optional H43 Linux application check has no general Linux WSL distro installed. Docker Desktop's private appliance is not a Linux application test host. H44 external oracle is NOT_COMPARABLE because a pinned matching libCacheSim setup with equivalent object and eviction semantics was unavailable. [Core dry-run](evidence/f1_3/core-dry-run-summary.json)

The bounded forecast and measured ZIP64 prototype are documented separately. Classroom's upload limit remains UNKNOWN. The owner should resolve that before F2. [Publication feasibility](PUBLICATION_FEASIBILITY.md)

F1.4 covers independent algorithm/reference and dataset provenance validation, workload budgets, statistics and paired comparisons, recovery censoring, figure correctness, claims and fairness limitations. [F1.4 handoff](F1_4_SCIENTIFIC_QA_PLAN.md)

Final verdict · **READY FOR F1.4.** All applicable P0/P1 passed. The optional Linux/external-reference limitations and the unresolved external Classroom limit are documented. Confirm that limit before F2.
