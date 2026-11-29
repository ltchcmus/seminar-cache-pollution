# F2.2 validation

## Commands

```powershell
.venv/Scripts/python.exe -m unittest dashboard.tests.test_dashboard -v
node --check dashboard/web/app.js
node dashboard/tests/browser.mjs --pilot
.venv/Scripts/python.exe -m dashboard.tests.audit_evidence --pilot
.venv/Scripts/python.exe -m pytest --collect-only -q
```

Run the browser and evidence tests against the launched local dashboard with the retained F1.5 pilot present. Node 24 uses the locally installed Chrome via DevTools. Set `DASHBOARD_CHROME` or `DASHBOARD_URL` for a different executable or local port. Without `--pilot`, the walkthrough stops after the screen and UI checks. The full browser walk-through takes several minutes for the actual pilot.

## Research invariance

The source fingerprint remains `9244d9de217d84295fb11c3715b794275321dde51285ee23d95dc4103270a483`. Git comparison against the official tag is empty for production, CLI, configuration, dependency locks, research tests, schemas and tracked results. Default pytest still collects 874 research tests. Their prior F1.5 full-pass evidence remains applicable. The F2.2 validation uses equivalence and collection rather than repeating the entire research test run.

## Dashboard checks

Fourteen dedicated tests cover the actual fixtures and LFU snapshots, bad input, compressed record pagination, CSV filtering, official launch rejection, fixed argument construction, duplicate jobs, controlled cancellation requests, environment separation, loopback HTTP and origin/path restrictions.

Browser coverage includes all eleven pages, desktop and a 430-pixel viewport, fixture and counterexample replay, real PostgreSQL and HTTP, LRU and Two-hit SQL counters, input preparation and verification, dry-run, smoke, pilot bundle charts, recovery, claim lineage and all three verifier scopes. Console logs record the actual CLI outcomes. F1.5 completed verification passed and official scope rejected the QA bundle as expected.

The final eight-run QA pilot exited 0. Its evaluation receipt recorded 40 figure files. All four DB runs independently verified exactly 6,896 keys, and the experiment recorded the frozen measurement SHA from a clean worktree. A separate two-run development job was interrupted after its first completed run. It exited 130, retained `execution.failed.json` with status `interrupted`, and had no success receipt. The owned DB containers stopped and volumes were kept.

Evidence API audit checked 142 unchanged F1.5 hashes, exact export bytes, four DB hit-rate rows and three paginated gzip records. It refused four unapproved file paths. The final browser capture also checked Play, Pause, Reset, Large type and 430-pixel chart layout. [Browser log](evidence/browser.txt) · [Unit log](evidence/unit.txt) · [Evidence API audit](evidence/api-audit.json)

An initial browser start check timed out at 20 seconds even though the service became healthy. The harness now allows for isolated worktree and Compose startup. The walkthrough also exposed a case-sensitive assertion for the uppercased guide label. The check now compares text case-insensitively. An initial dashboard pilot reused four smoke fixture rows in a development volume. The dashboard runner now allocates a fresh Compose project and port per DB job. Both initial and final attempt artifacts are retained locally.

[Rendered screenshots](screenshots/) · [Feature matrix](FEATURE_COVERAGE.md)
