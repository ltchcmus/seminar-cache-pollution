# F1.5 final validation report

## Candidate and environment

F1.5 started at `d7fdd5d6144cf68fcce0a93cdab5ce0f327908d6` on `fix/rc1-qa-findings`. The F1.4 test commit `92417c1df2b919bfd4cb855c57bf7b7af5bf007a` differs from the candidate only in documentation and evidence. The full public clone verified 798 tracked files. The release candidate uses the same executable source as the F1.5 measurement, with a documentation and evidence closure on top. [Fresh clone](FRESH_CLONE_REPRODUCIBILITY.md) · [Source receipt](evidence/f1_5/identity.json)

CPython 3.12.5 and 47 locked dependencies passed install, import during tests and `pip check`. The host was Windows AMD64 with 12 logical CPU cores and 16,931,676,160 bytes of RAM. Docker client/server 29.6.1, Compose v5.3.0 and PostgreSQL 16.15 ran with fresh isolated volumes. The two pinned inputs, ten workloads and 26 descriptors matched the reference audit.

## Regression and final pilot

The full suite passed **874 tests in 626.94 seconds**, with zero failures, errors or skips and one Starlette TestClient warning. Corruption and interruption cases ran in the normal collection, including 60 evaluation completion/integrity cases and 21 runtime QA cases. The first pilot supplied input to the suite. Its receipt correctly indicated a dirty Git status caused by untracked console logs. The final pilot follows the full regression and smoke on a clean clone, and has its own independent audit. [Regression report](FINAL_REGRESSION_REPORT.md) · [Final pilot report](FINAL_PILOT_REPORT.md)

## Coverage and findings

The historical evidence audit checked all ten compact F1.4 evidence entries against their inventory and reconciled the tested files against Git. The original 45 technical and 39 scientific groups are accounted for. Forty-three technical and 37 scientific groups were applicable. H43/T35 remain NOT_RUN with only the Docker WSL2 appliance available. H44/T36 remain NOT_COMPARABLE with no pinned equivalent external oracle. Historical measurements retain their original identity. [Technical ledger](TECHNICAL_QA_LEDGER.csv) · [Scientific ledger](SCIENTIFIC_QA_LEDGER.csv)

The original findings were reconciled with their tests and prior raw evidence. F1.5 corrected two documentation findings involving the pilot prerequisite and official output staging. Scoped source and history review found no credential signature or reviewer-local path in executable code. Production replay retains one outstanding request, zero retries, a loopback server, and separate diagnostics outside timed intervals. The historical Docker pipe trigger and historical PostgreSQL timeout trigger remain unknown. [Final findings disposition](FINAL_FINDINGS_DISPOSITION.md)

## Scientific freeze and official plan

All 142 original RC1 pilot files match Git blobs at the protected RC1 SHA by SHA256. Frozen inputs, cache algorithms, schemas, dependencies, phase/timing boundaries, recovery definitions and scientific settings match RC1. The core dry-run independently matched the Cartesian condition set, five repeats, deterministic order, workload hashes and paired conditions. Two dry-runs were byte identical. The plan contains 360 SIM runs, 20 DB runs, and respectively 21,600,000 and 240,000 requests. [Core dry-run](evidence/f1_5/core-dry-run.json) · [Preflight](evidence/f1_5/preflight.json)

## Handoff

[Release readiness](RELEASE_READINESS.md) records the final checklist and technical verdict. [Publication feasibility](PUBLICATION_FEASIBILITY.md) records storage and the separate instructor confirmation. [Official benchmark runbook](OFFICIAL_BENCHMARK_RUNBOOK.md) · [F2 release plan](F2_RELEASE_PLAN.md)
