# Công → Hậu: technical release candidate

Repository https://github.com/ltchcmus/seminar-cache-pollution. Candidate branch `main` after the authorized S7 fast-forward; annotated tag `seminar-rc1`. Resolve exact released commit with `git rev-parse seminar-rc1^{commit}` and compare remote tag/main as recorded in S7_REPORT/final delivery. A report-only release commit may follow tested source; S7_REPORT names both commits and verifies the difference. Do not move an existing RC tag. New defects require Công's fix and a new candidate tag.

## Install and check identity

Follow README's fresh-clone sequence exactly. `git clone ...`, `git checkout --detach seminar-rc1`, `git status --porcelain`, `git show -s --format=fuller HEAD`. Check clean tree, Python3.12.5, unchanged requirements.lock and frozen measure/scenarios.json. Install pinned dependencies into a new venv, editable package with --no-deps --no-build-isolation, then pip check. No existing venv/workload/raw/local.env needed. Windows is the tested Python platform; Linux Python is NOT RUN and belongs in independent QA if available.

Docker Desktop/Compose v2/Linux containers; PostgreSQL16.15 digest pinned in docker-compose.yml;1CPU/512MiB,128MiB shared_buffers, pool2, one API worker, serial client. Use a unique `COMPOSE_PROJECT_NAME` and unused `CACHEPOL_DB_PORT` in the same shell for Python and Compose. Generate own ignored .env once. Never reuse another clone's volume/password, delete volumes or run competing traffic. Reserve≥20GB free disk; see S7_REPORT storage evidence and limitations.

## Execute in order

README gives exact Windows commands; replace `.venv/Scripts/python.exe` with `.venv/bin/python` only on a separately validated Linux host.

1. Start isolated QA DB, `scripts/local_db.py init` and `health`.
2. `python -m measure prepare` downloads/checks pinned source; `python scripts/verify_prepared_data.py --data-dir data --output data/s7-development/prepared-audit.json` independently reconstructs inputs.
3. Execute README's new two-run development fixture (never copy an old root), then `python -m pytest -q`; real PostgreSQL, driver/CLI/evaluation and corruption tests are required, never skipped. Targeted commands in QA_RUNBOOK.
4. `python -m measure smoke --output data/s7-development/qa-smoke-01` verifies fixtures/counterexample using actual HTTP/PG.
5. `python -m measure reproduce --profile core --dry-run`:380 unique runs,360SIM+20DB,21840000 requests; execute none.
6. New dedicated project/port/volume for pilot; `python -m measure reproduce --profile pilot-paired --purpose pilot --offline --output data/s7-development/qa-pilot-01` (8 runs). `python scripts/check_pilot_parity.py --results data/s7-development/qa-pilot-01 --models data/s7-development/qa-models-01 --output data/s7-development/qa-parity.json` checks all48000 DB requests against the DB-length simulator adapter. This is not latency parity or a core SIM descriptor.
7. `python -m measure verify --results data/s7-development/qa-pilot-01 --profile development`. Default core verification must reject that root. Inspect paired tables, controls, recovery/censor status, figures and claims yourself.

## Independent QA and official execution gate

These developer logs do not perform Hậu's independent QA. Hậu must run the actual application, inspect sample raw counters/content/SQL/memory, run negative checks, and record findings plus exact SHA/environment/commands/exits. Send defects to Công, preserve raw attempts, retest the replacement candidate. Do not edit algorithms, frozen config, raw outcomes or expectations to make a result pass.

Only after independent QA and designated-host readiness: freeze host/image/source/dependencies/workloads/DB contents/load, choose an idle dedicated DB project/port and clean candidate. Run `python -m measure reproduce --profile core --purpose official --offline --output results/OFFICIAL_ID`. This command is code/dry-run audited, not executed at S7. It performs prepare→execute→aggregate→plots→verify, five real repeats, full60000SIM/12000DB lengths. Then `python -m measure aggregate --results results/OFFICIAL_ID` and `python -m measure verify --results results/OFFICIAL_ID`. Do not merge latency evidence across hosts/source epochs. No configuration tuning based on pilot benefit.

S5 execution forecast~65min excludes S6 parsing/audit/render; allow additional substantial time and use the measured S7 pilot only as a host-specific estimate, not a guarantee for LFU/other traces/capacities. Full stored raw forecast~2.50GB already compressed, logical~51.7GB, conservative Git+raw ZIP~5GB plus overhead. Stream gzip; do not inflate all logs. Keep all request evidence. Publish per-run files in conservative<512MiB push batches; check per-file<50MiB, no Git file>100MiB, no push≥2GiB. Public Git evidence and full ZIP including.git must be accessible without private credentials; Classroom upload limit requires human confirmation before final submission. No scope reduction is authorized.

## Failure, restart and handoff

Nonzero/error/failed or incomplete marker means no official verification PASS. Retain raw/partials/locks and inspect their provenance; use a new root. There is no automatic resume. Never retry only the fastest policy or silently exclude slow successful runs. Source fixes require declared new candidate and reruns of affected paired blocks; preserve prior attempts. Finish active requests, stop owned API, `docker compose stop postgres` in the same project environment; keep volume/password. Unrelated resources are out of scope.

Send QA_REPORT/FINDINGS and MEASUREMENT_HANDOFF with candidate/tag/config/workload hashes, host/environment, complete plan/receipts/raw, actual counts/failures/exclusions, commands/exit codes, integrity/verification.json, all summary/paired/recovery tables, figures/plot_data.json, claims.csv and public transfer checksums. Record actual demonstration logs/screenshots, not generated terminal footage. Thịnh must trace each headline to raw before publication. Current S7 pilot is not official findings or completed Hậu QA.


S7 measured pilot:377.29s one-command/eight runs, full request parity PASS. Pilot-derived projection on the same host is68.29min raw execution +79.63min for three reader passes ≈147.91min, before other overhead. Budget3–4h for one full official invocation on a comparable otherwise idle host, then validate with Hậu's own pilot; this is not a guarantee or coverage of secondary traces/capacities/LFU. `reproduce` already generates and verifies everything. Standalone `aggregate`/`verify` commands are optional re-audits, not mandatory extra steps: current CLI aggregate performs4 raw reads and verify2, so another full aggregate can add substantial time. Working compressed forecast from the limited pilot is2,560,254,720B versus S5's2,496,002,725B; neither is an actual full matrix size. Minimum20GB for one full run/Git/ZIP workspace, recommend30GB when retaining another full independent run/clone and failed attempts. Classroom limit remains NOT VERIFIED; human confirmation is required before final submission.
