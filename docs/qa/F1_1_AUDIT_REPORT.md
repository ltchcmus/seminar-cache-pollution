# F1.1 audit report

**Verdict · READY FOR F1.2.** The two independently reported evaluation defects reproduce on the RC1-equivalent tree. The fix plan also covers two related variants confirmed during this audit. Live technical QA still needs a running Docker Engine. The present verdict authorizes moving to the fix stage and does not establish release or official measurement readiness.

## Repository and reproducibility

Work took place in the authoritative local seminar-cache-pollution repository. Starting branch main was clean at `1702241aaeb4f839ea8be7bf2d3b1bee9686c18d`, equal to origin/main. RC1 peeled to `132ccb00fdb5b8e23de74c6311f6d23aada715b0`. Both review heads were merged on `fix/rc1-qa-findings`; integration point `8c5895848ecdade7a9d7a6cb25a08e291c81d3a5` contains both reviewer histories. The audit-only commit follows that integration point. The final delivery records the resulting push SHA. See [PR review and ancestry](PR_REVIEW_REPORT.md).

Production code, existing tests, dependency locks, schemas, dataset metadata, timing, memory accounting and research config match RC1. The actual dry-run confirmed 360 SIM, 20 DB, five repeats per condition and 21,840,000 total requests. Default pytest collection remained 692. A targeted local run passed 425 (412 baseline tests plus 13 independent historical pilot cases) in 43.29 seconds. The full local suite was outside this audit. See [targeted log](evidence/targeted.txt) and [plan](evidence/recovery_and_plan.json).

## Reviewer evidence

Hậu's 412 passing tests are confirmed in JUnit. His wider 463/4/29 attempt has no delivered underlying JUnit or command log. H31's malformed CSV row was interpreted from the report and command evidence, and 29 original H matrix definitions remain unavailable. Thịnh's 692 baseline passes and 84 pass/2 fail independent case split are supported by distinct JUnit node sets. The fresh eight-run pilot and 48k parity are supported by delivered run/verification logs and inventory. The full external ZIPs, original fresh raw bundle, unpublished logs and generated parity model streams were unavailable. The compact PR ZIP and published RC1 pilot were accessible. Counts distinguish reviewer runs, reruns and group dispositions. See [artifact check](evidence/review_inventory.json) and [PR report](PR_REVIEW_REPORT.md).

## T-001 and F11-01

Read-only comparison of tagged recovery tables and claims identifies absent control IDs and paths despite the matched pair being present in the per-run table. For DB s25 LRU the control is `raw/db/cluster052-db-c05-s00/lru_all/run_1.json`. All four nonzero-scan layer/policy conditional median groups have that class of omission. Recovery rates, recovered/censored/unavailable counts, ordinary recovery observations and eight nonzero-scan paired recovery claims also inherit incomplete lineage. Zero-pollution controls are self-matches and should appear once. Both policies' control paths are needed for a paired recovery comparison.

The 13 independent pilot checks include integer threshold recomputation, replay and per-run window/value assertions. The observed pilot recovery numbers matched. A three-repeat controlled calculation produced one recovered, one censored and one unavailable, median 600 from n=1 and rate 0.5 from denominator 2. The zero-control fixture recovered after the third window and flagged all zero-control windows. This does not constitute an actual five-repeat experiment. Require a multi-repeat lineage regression and preserve metric-specific sample counts. The proposed patch deduplicates paths for recovery summaries and inherits corresponding IDs but leaves ordinary and paired recovery claim construction outside its scope. Both patches passed applicability checks and remained unapplied. See [recovery evidence](evidence/recovery_and_plan.json) and [claim paths and control IDs](evidence/probes.json).

## T-002 and F11-02

The same development verify CLI ran against separate scratch copies of the tagged eight-run pilot. The scratch harness hashes all original 142 files before and after the probes. A successful raw inspection explicitly calls `measure.verify.inspect`. That operation says the raw runs reconcile. Completed verification must additionally check delivery artifacts and should have its own explicit scope.

| Probe | Expected exit under intended scope | Actual exit |
| --- | ---: | ---: |
| Unchanged evaluated bundle | 0 | 0 |
| Missing plot_data.json | 1 | 0 |
| Missing PNG | 1 | 0 |
| Missing SVG | 1 | 0 |
| Missing evaluation receipt | 1 | 0 |
| Duplicate figure mapping | 1 | 0 |
| Wrong figure name | 1 | 0 |
| Wrong layer | 1 | 0 |
| Modified plot mapping data | 1 | 0 |
| Corrupted PNG contents | 1 | 0 |
| Broken claim figure reference | 1 | 1 |
| Stale derived CSV | 1 | 1 |
| Invalid raw run summary digest | 1 | 1 |
| Invalid added evaluation digest | 1 | 0 |
| Absent all recognized derived tables/figures | 1 | 0 |
| Explicit raw inspection without mapping | 0 | 0 |

Exit 1 for a broken claim reference and stale table comes from deterministic table comparison. Exit 1 for an invalid raw digest comes from the run receipt check. Exit 0 for the invalid evaluation digest probe means the verifier ignores the inserted checksum field. RC1's receipt has no actual digest contract. The mapping probe changes mapped contents without altering raw or CSV. The baseline and explicit raw checks serve as controls. The inventory patch checks expected layer/name pairs, mapping count, declared figure count and file presence when a receipt exists. It leaves the missing-receipt fallthrough, mapping data and image bytes, receipt identity/digests and failed finalization semantics uncovered. The current runner calls verification before writing the evaluation receipt, so a completed guard must be coordinated with finalization.

## Architecture audit and remaining questions

| Module path | Trace through the system and audit limit |
| --- | --- |
| src/cachepol/policies.py | Shared factory and policy counters underpin both layers. The differential tests and independent raw pilot replay covered policy outcomes and warm-cache state. |
| src/cachepol/trace.py, workload.py | Acquisition validates byte length and SHA, parsing keeps source order, and generated workload/manifests lock identity and capacity. Thịnh's independent normalization and checksum evidence covers the frozen slices. The present audit reused prepared inputs. |
| src/cachepol/simulator.py | Descriptor/budget/run identity validation links replay to frozen inputs. Existing tests and independent pilot windows cover serial parity, fixture and counterexample. |
| src/cachepol/db.py, service.py | Parameterized SQL, payload verification, generation/condition guards and counter deltas support correctness. Live contention across reset/outage and independent statement counting remain F1.3 tasks. |
| src/cachepol/driver.py, hosting.py | Serial client, request timing and phase/SQL snapshots feed raw evidence. Reviewer parity is evidence for the tagged inputs; no fresh live execution was performed here. |
| measure/cli.py, planning.py, runner.py | Planned pairs and repeats stay fixed. The output root must be new, so failed jobs are retained and restart uses another root. Coexisting raw-success and evaluation-failed markers warrant a targeted fault fixture. |
| src/cachepol/storage.py, evidence.py and measure/reader.py | Immutable path publication and stored/logical checks cover run evidence. Reader checks request/phase counts, windows, DB deltas, timing and workload identity. Invalid raw receipt digest was rejected in the controlled probe. |
| measure/statistics.py, recovery.py, aggregate.py | Repeat differences and conditional medians have separate denominators. Matched-control provenance defects are confirmed. No numerical defect was observed in the checked pilot and controlled fixtures. |
| measure/plots.py, verify.py | Plots map plotted rows to tables. Completed delivery verification needs inventory and receipt checks beyond recomputation of present tables. |

SUS-01 is the finalization marker ambiguity pending a controlled fault fixture. SUS-02 is a live reset/outage coverage question. Neither is classified as a newly reproduced runtime defect. F11-01 and F11-02 are confirmed publication-related extensions. Review artifacts and this audit give no basis for changing policy semantics, tuning to pilot results or amending the frozen experiment.

## Environment and handoff

Local Windows venv runs CPython 3.12.5, pip check passed, Compose client is v5.3.0, and drive C had 83,190,292,480 bytes free at check time. `docker info --format '{{.ServerVersion}}'` failed to open the Docker Desktop Linux Engine named pipe. PostgreSQL readiness is blocked on Engine connectivity and was not asserted. No Docker container or volume was changed. Linux is evidenced for Thịnh's input regeneration only. F1.3 requires isolated Docker, fresh data preparation, real SQL/API/phase/reset/failure and four full parity cases. F1.4 needs recovery and completion retests plus portable independent assertions. F1.5 needs final full regression and fresh development reproduction.

Deliverables are the [findings register](FINDINGS_REGISTER.md), [CSV](FINDINGS_REGISTER.csv), [technical ledger](TECHNICAL_QA_LEDGER.csv), [scientific ledger](SCIENTIFIC_QA_LEDGER.csv), [fix plan](FIX_PLAN.md) and [compact evidence](evidence/). Publish only the audit branch with an ordinary push. The RC1 tag and origin/main are checked after publication.
