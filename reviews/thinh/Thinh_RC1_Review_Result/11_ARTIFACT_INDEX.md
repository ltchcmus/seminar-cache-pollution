# Review artifacts

| Artifact | Where to start |
|---|---|
| Verdict, quantities and conditions | `00_REVIEW_SUMMARY.md`, `01_SOURCE_ENVIRONMENT.md`, `02_TEST_REPORT.md` |
| Every case and group disposition | `03_TEST_LEDGER.csv`. Filter `existing_or_new` to distinguish baseline, independent tests and matrix rows. |
| Confirmed findings, reproducers and proposed patches | `04_FINDINGS.md`, `05_FINDINGS.csv`, `reproducers/test_publication.py`, `reproducers/T-001.patch`, `reproducers/T-002.patch`, `07_FIX_PROPOSALS.md` |
| How to reproduce | `06_REPRODUCTION.md`, `tests/`, `evidence/pilot-plan.md` |
| Gaps, AI use and scientific interpretation | `08_COVERAGE_GAPS.md`, `09_AI_LOG.md`, `10_PROJECT_UNDERSTANDING.md` |
| Source, configuration and lock | `evidence/source.txt`, `evidence/final-integrity.txt`, `evidence/config-hashes.json`, `evidence/lock.log`, `evidence/postgres-image.txt` |
| Command arguments, durations and exits | `evidence/commands.jsonl`. Each named command has a log. The JUnit files carry per-case times and outcomes. |
| Publisher acquisition and prepared bytes | `evidence/*.acquisition.json`, `evidence/prepared-audit.json`, `evidence/oracles.xml`, `evidence/wsl-hashes.log`, `evidence/linux-offline-retry.log` |
| Existing suite and actual HTTP/SQL demo | `evidence/suite.log`, `evidence/suite.xml`, `evidence/smoke.log`, `evidence/demo.log` |
| Independent input, policy, stats and recovery checks | `evidence/oracles.log`, `evidence/oracles.xml`, `evidence/boundaries-final.log`, `evidence/boundaries-final.xml` |
| Predeclared paired pilot and model parity | `evidence/pilot.log`, `evidence/parity.log`, `evidence/parity.json`, `evidence/verify.log`, `evidence/pilot-oracle.log`, `evidence/pilot-oracle.xml` |
| Full pilot in the external ZIP | `evidence/pilot/` contains raw, manifests, all decoded-table exports, plots and verification. `evidence/pilot-files.csv` gives the size and SHA256 of every file relative to that directory. `evidence/pilot/evaluation/per_run_metrics.csv` and `evidence/pilot/raw/db/` are starting points for the results and provenance. |
| Compact PR edition | Omits the 8-run bulk directory while retaining the same inventory, checked evidence, tests and review documents. The exact original also remains under `thinh-rc1-source/data/s7-development/thinh-pilot/` in the review workspace. The repository README lists both ZIP hashes and sizes. |
| Finding evidence, two evidence roots | `evidence/regressions.log` / `regressions.xml` (tagged pilot) and `evidence/fresh-regressions.log` / `fresh-regressions.xml` (new pilot). Each invocation returns 1 for two failed regression expectations. |
| Earlier attempts | `evidence/boundaries.log` and XML retain the initial CLI-error-message expectation; the corrected eight-case run is separate. `evidence/linux-offline.log` retains the initial archive failure. `evidence/historical-oracle.log` and XML retain the separate tagged-pilot audit and its test-only deprecation warning. |
| Integrity | `SHA256SUMS.txt` lists every delivered file except itself, for the edition in hand. Run `python tests/verify_delivery.py` from its root. Git records the independently verified release tag; the hashes do not authenticate future independent executions. |

The source run's generated cache, extra model streams, DB volumes and dependency environments remain outside the review package. `evidence/parity.json` names the four model streams and their digests. Rebuild them with the parity command in the reproduction guide. Original command logs stay on the review host. Path, hostname, line-ending and terminal whitespace normalization apply to exported diagnostics; scientific pilot bytes are preserved intact.
