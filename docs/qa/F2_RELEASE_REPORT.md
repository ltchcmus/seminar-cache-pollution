# F2 release integration

## Technical preflight

The starting branch was `fix/rc1-qa-findings` at `b29bb84f0f151f2cb4515ba0d9c67b91834d60cc`. Origin main started at `1702241aaeb4f839ea8be7bf2d3b1bee9686c18d`. Both reviewer commits and the F1.5 measurement SHA `d7fdd5d6144cf68fcce0a93cdab5ce0f327908d6` are ancestors of the candidate.

The F1.5 closure changes only documentation, ledgers and QA evidence, including two evidence helpers outside the maintained tests and benchmark entry points. The 27 production file hashes, tests, orchestration, scientific inputs/configuration, lock, Compose, ignore rules and protected historical outputs match the tested Git tree. F2 audited the 874-test JUnit, 15-case independent pilot JUnit, complete pilot inventory, 43 technical and 37 scientific groups, reviewer artifacts and all 142 RC1 checksums. The 874-test run and pilot are F1.5 results. H43/T35 remain conditional NOT_RUN and H44/T36 optional NOT_COMPARABLE. [Candidate audit](evidence/f2/acceptance.json) · [Findings](FINAL_FINDINGS_DISPOSITION.md)

Recovery provenance, evidence integrity and interrupted evaluation fixes remain covered by the maintained regressions. Reset, actual SQL failure and cancellation behavior was exercised in F1.5. Server COPY timeout rollback and explicit reseed retain F1.3/F1.5 evidence. The historic Docker named-pipe disappearance has no established cause. F1.5 instructions now prepare the pilot prerequisite before the suite and require ignored staging for official output. The current tracked secret signature scan found no matches. Review history, attribution and intentionally failing historical artifacts remain separate from default collection under `tests/`.

F2 reran completed development verification on the retained pilot. It passed all eight runs. Official scope rejected the same QA bundle with exit 1.

## F2 checks performed

Two executions of the exact official CLI with `--dry-run` produced identical stdout and matched the F1.5 plan. The independent matrix check validated 380 unique runs, 130 paired blocks, all five repeats, matched zero-scan controls, budgets and workload digests. There are 360 SIM runs and 21,600,000 SIM requests plus 20 DB runs and 240,000 HTTP/PostgreSQL requests. The dry-run created no output root. [Full plan](evidence/f2/core-plan.json) · [Input audit](evidence/f2/inputs.json)

Windows 11 with Intel i5-11400H, 12 logical CPUs and approximately 16.9 GB RAM used High performance power mode. Python 3.12.5 matched all 47 pins and pip check passed. Docker client/server 29.6.1, Compose v5.3.0 and PostgreSQL 16.15 responded. The new F2-only project initialized successfully and independently verified all 6,896 deterministic payloads. Repeated seed and prewarm succeeded. The F2 database container was stopped and its volume retained. Background desktop apps were present. Repeat the idle-host check immediately before F3. [Environment receipt](evidence/f2/environment.json)

## Release and approval

The immutable source selector is annotated tag `seminar-v1.0.0`. The [release manifest](RELEASE_MANIFEST.json) records source and configuration digests, and the integration receipt records the tag object and peeled source after publication. F2 excludes official benchmark execution. Publication remains `PENDING_INSTRUCTOR_CONFIRMATION`, and benchmark authorization is `HOLD_PENDING_PUBLICATION_CONFIRMATION`. [F3 execution plan](F3_EXECUTION_PLAN.md) · [F4 analysis plan](F4_ANALYSIS_PLAN.md)

**Technical verdict: RELEASE_FROZEN.** Main fast-forwarded to `229d327f4a4653891805eb81c3e95fc902a2afc4`. Both reviewer commits remain ancestors. GitHub recognizes PR #1 and PR #2 as merged into main. The annotated tag and peeled SHA matched on origin, with the historical RC1 ref unchanged. The metadata commit after the tag records that verification and is a separate Git identity. F3 and F4 must use the tagged measurement source. [Integration receipt](evidence/f2/integration.json)
