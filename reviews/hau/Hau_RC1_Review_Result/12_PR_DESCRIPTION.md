# test(qa): independent technical review and release validation

## Tested source

- Release tag: `seminar-rc1`
- Tested SHA: `132ccb00fdb5b8e23de74c6311f6d23aada715b0`
- Branch base: `origin/main` at `1702241aaeb4f839ea8be7bf2d3b1bee9686c18d`
- No executable-source or scientific-configuration delta was found between those revisions.

## Coverage and results

- 412 policy, differential, trace and simulator tests passed.
- Dependency installation, `pip check`, imports, source compilation and the non-executing core dry-run passed.
- Dry-run reported 380 planned runs (360 SIM, 20 DB) and 21,840,000 requests.

## Findings

- High release-validation blocker: the required CPython 3.12.5 runtime and Docker Linux engine were unavailable. The present CPython is 3.12.10, which the workload guard rejects.
- No confirmed production-code defect or proposed production patch.

## Evidence and remaining blockers

- JUnit evidence: `reviews/hau/Hau_RC1_Review_Result/evidence/unit-core.xml`
- Ledger, reproduction steps, findings and gaps: `reviews/hau/Hau_RC1_Review_Result/`
- The complete external package is `Hau_RC1_Review_Result.zip`.
- Real PostgreSQL/HTTP/SQL checks, DB parity and the QA pilot are not executed. Retest all blocked P0/P1 cases on an exact CPython 3.12.5 host with Docker Desktop Linux engine before a release decision.
