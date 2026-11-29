# Cache Pollution: Can Caching More Make Your Database Slower?

CSC13114 — Advanced Web Application Development. At a fixed total logical cache budget, how does bounded two-hit admission change backend reads versus admit-all LRU under unmodified and scan-injected Twitter read traces, and what are the p95 latency, recovery and memory trade-offs?

Baseline: LRU Admit-All (`lru_all`). Proposed: LRU + Bounded Two-hit Admission (`lru_twohit`), reserving 10% of total logical budget for bounded ghost metadata. LFU (`lfu_all`) is supplementary. Primary dataset cluster052 for simulation/PostgreSQL, secondary cluster017 simulation; source details and reported prefix hashes in [docs/DATASET.md](docs/DATASET.md).


The technical pipeline implements trace acquisition → verified deterministic workloads → shared cache policies → simulator / real FastAPI + PostgreSQL HTTP replay → raw evidence → independent verifier → statistics/recovery → PNG/SVG → claims ledger. Scientific contract/schema v2 and the core380-run matrix remain frozen. S7 is developer integration/pilot, not Hậu's independent QA or official measurement. [S7 report](docs/S7_REPORT.md), [technical handoff](docs/CORE_HANDOFF.md), [QA runbook](docs/QA_RUNBOOK.md), [research handoff](docs/RESEARCH_HANDOFF.md), [contributions](CONTRIBUTIONS.md).

## Requirements and fresh clone (Windows)

Use Git, CPython **3.12.5**, Docker Desktop with Linux containers and Compose v2. Reserve **20GB free disk** for official working evidence/Git/ZIP/temporary overhead, in addition to an otherwise usable host. Use an idle host and one benchmark at a time. No Redis, external API, paid LFS or private dataset credentials are needed.

```powershell
git clone https://github.com/ltchcmus/seminar-cache-pollution.git
cd seminar-cache-pollution
# After the RC is published, pin the annotated tag; do not use a moving candidate.
git checkout --detach seminar-rc1
py -3.12 -m venv .venv
.venv/Scripts/python.exe --version
.venv/Scripts/python.exe -m pip --isolated install -r requirements.lock
.venv/Scripts/python.exe -m pip install -e . --no-deps --no-build-isolation
.venv/Scripts/python.exe -m pip check
```

Activation is optional. Check Python3.12.5, not merely any3.12. POSIX uses `.venv/bin/python` and `python3.12 -m venv .venv`; Linux Python execution is NOT RUN at S7 unless explicitly recorded in S7_REPORT. The remaining deprecation is Starlette's in-process TestClient/httpx transport; real HTTP uses Uvicorn/HTTPX. Pins are intentionally retained.

## Independent database state

Choose a new Compose project name and unused port for each independent clone/QA/pilot/official session. This isolates the named volume; reusing the default project with a newly generated password cannot authenticate to an old volume. Never delete someone else's volume to fix this.

```powershell
$env:COMPOSE_PROJECT_NAME = 'cachepol-my-qa-01'
$env:CACHEPOL_DB_PORT = '55437'
.venv/Scripts/python.exe scripts/local_db.py init-env
docker compose config --quiet
docker compose up -d --wait postgres
.venv/Scripts/python.exe scripts/local_db.py init
.venv/Scripts/python.exe scripts/local_db.py health
```

Keep the same shell/environment for subsequent commands. `init-env` creates an ignored random password once and refuses overwrite. Process environment wins over the default port in .env; the service and Compose see the same port. Do not set only `docker compose -p` while leaving Python orchestration pointed at another project. [Docker project precedence](https://docs.docker.com/compose/how-tos/project-name/) documents `COMPOSE_PROJECT_NAME` overriding the file's default name (checked2026-11-28). Fixed PostgreSQL16.15 image digest, CPU1/RAM512MiB/pool2/one API worker are in [DB_SETUP](docs/DB_SETUP.md).

## Prepare, verify, test, smoke

Prepare before the full suite: real integration tests require generated workloads. The two pinned8MiB Twitter prefixes and source documents are downloaded online, checked, then transformed; existing development inputs are not required.

```powershell
.venv/Scripts/python.exe -m measure prepare
.venv/Scripts/python.exe scripts/verify_prepared_data.py --data-dir data --output data/s7-development/prepared-audit.json
.venv/Scripts/python.exe -m measure reproduce --profile core --dry-run
.venv/Scripts/python.exe -m measure reproduce --profile development --purpose development --offline --output data/s5-development/execution-02
.venv/Scripts/python.exe -m measure smoke --output data/s7-development/smoke-01
```

Dry-run must list360 SIM+20 DB,21840000 requests, five repeats per condition/policy; it executes no replay. The new two-run development root is a freshly executed shared QA fixture at the legacy test-helper path; it never imports old development results. If omitted, evaluation tests create equivalent real runs automatically and take longer. The suite requires real PostgreSQL, including a controlled outage test on this project's DB: run it without concurrent applications/benchmarks. No required integration tests silently skip. Smoke is fixture-only: original total SELECTs LRU6/Two-hit6/LFU5, counterexample2/8/2; smoke is not research evidence. Use a fresh output path every time.

Offline: after successful online prepare, add `--offline`. To import another complete verified cache, `python -m measure prepare --import-cache PATH` requires its raw/ two prefixes and pinned README/LICENSE; exact hashes still validate. See [DATASET](docs/DATASET.md), [WORKLOAD](docs/WORKLOAD.md), [SIMULATOR](docs/SIMULATOR.md), [SERVICE](docs/SERVICE.md), [BENCHMARK](docs/BENCHMARK.md), [EVALUATION](docs/EVALUATION.md).

## Real paired pilot and one-command reproduction

Use a separate fresh DB project/unused port (e.g. `cachepol-my-pilot-01`,55438), retaining .env and existing QA volume; new project means a new empty volume. Do not run QA or smoke against that pilot DB. The CLI starts its DB and new API process automatically.

```powershell
$env:COMPOSE_PROJECT_NAME = 'cachepol-my-pilot-01'
$env:CACHEPOL_DB_PORT = '55438'
.venv/Scripts/python.exe -m measure reproduce --profile pilot-paired --purpose pilot --offline --output data/s7-development/pilot-01
.venv/Scripts/python.exe scripts/check_pilot_parity.py --results data/s7-development/pilot-01 --models data/s7-development/pilot-models-01 --output data/s7-development/pilot-parity.json
.venv/Scripts/python.exe -m measure verify --results data/s7-development/pilot-01 --profile development
$env:COMPOSE_PROJECT_NAME = 'cachepol-my-qa-01'
$env:CACHEPOL_DB_PORT = '55437'
$env:THINH_PILOT = 'data/s7-development/pilot-01'
.venv/Scripts/python.exe -m pytest -q
```

`pilot-paired` is the exact S7 eight-run operational subset: cluster052,5% capacity,0/25% scan,two primary policies,one repeat in SIM and DB, full60000/12000 requests. The legacy `pilot` remains seven runs for compatibility. Core semantics are unchanged. `development` is a two-run quick end-to-end profile. Reproduction performs prepare, execution, aggregate, plots and independent verification, then writes evaluation.json. Pilot/development never pass default official verification.

The maintained independent pilot tests read the bundle named by `THINH_PILOT`. For release validation, use the first pilot as the regression input, then run smoke and the final pilot after the full suite. Use a fresh project, port and output root for the final pilot.

Công owns official measurement and follows the [official benchmark runbook](docs/qa/OFFICIAL_BENCHMARK_RUNBOOK.md) after release authorization. Use a new dedicated project/port/volume, clean checkout and new output root, with frozen host/config and no competing workloads.

```powershell
.venv/Scripts/python.exe -m measure reproduce --profile core --purpose official --offline --output data/s7-development/official-staging/OFFICIAL_ID
.venv/Scripts/python.exe -m measure verify --results data/s7-development/official-staging/OFFICIAL_ID --profile core --scope official
```

S5 estimated execution~65min, excluding acquisition/install and S6 audit/render passes. Plan additional substantial evaluation time; S7_REPORT records actual pilot/analysis durations and extrapolation limits. Stored raw forecast~2.50GB already gzip1, logical~51.7GB. Final ZIP including raw and.git may approach5GB plus overhead; reserve20GB and do not materialize plaintext logs. Pilot cannot guarantee other traces/capacities/LFU timings. No best-run selection or scope/repeat reduction.

## Outputs, audit and publication

`ROOT/manifests/` stores immutable plan and run receipts; `ROOT/raw/<layer>/<scenario>/<policy>/run_n.json` links complete request/auxiliary/boundary evidence. Root `summary.csv`, `phase_windows.csv`, `claims.csv`, `evaluation/*.csv`, `evaluation/tables.md`, `figures/*.png|svg`, `figures/plot_data.json`, `verification.json` and `manifests/evaluation.json` are the entry points. execution.json establishes raw completion; evaluation.json establishes evaluation completion. Existing historical pending_S6 text is not an evaluation PASS.

Statistics are per scientific condition/repeat; nearest-rank HTTP percentiles are computed per run before Type7 repeat summaries. Recovery uses matched zero-scan corresponding windows, three consecutive windows≥95%, with null+censored limits. No modeled reads/actual SQL, logical/RSS memory or serial/production concurrency equivalence. Claims link numbers to raw paths/methods/units/scope; retain unfavorable/neutral observations.

A small public historical DB example can be verified without a running database:

```text
python -m measure verify --results results/development/s6-db-parity --profile development --scope raw
```

Publish complete per-run gzip logs plus checksums, not summaries replacing logs. Check each file<50MiB conservatively (GitHub blocks>100MiB); push batches<512MiB, well under2GiB/push. GitHub recommends repositories ideally<1GB/strongly<5GB. Links/access date and measured packaging are in S7_REPORT. Native Git blob sharing may save identical content while retaining all execution paths/receipts; do not deduplicate away independent executions. Final ZIP64 must include.git and all claimed raw, exclude.env/.venv/downloaded sources. `git archive` alone omits.git. Latest Classroom upload limit is NOT VERIFIED; members must confirm submission hosting/size before final submission.

## API demo, shutdown and troubleshooting

The optional [Cache Pollution Lab dashboard](dashboard/README.md) provides point-and-click fixture replay, a local PostgreSQL and HTTP lab, and read-only evidence exploration. Start it with `.venv/Scripts/python.exe -m dashboard.server`. Dashboard jobs and database resources use separate staging and leave official execution to the frozen runbook.

After prepare and DB init: `python scripts/local_db.py seed`, `python scripts/local_db.py prewarm`, then `python scripts/serve.py --policy lru_all --budget 360473 --profile core --port 18084`. In another terminal, `Invoke-RestMethod http://127.0.0.1:18084/health` and `/stats` inspect the actual application. Item keys must be URL-encoded; QA_RUNBOOK includes examples. Stop API with Ctrl+C, then `docker compose stop postgres` in the same project environment. Volumes/credentials are retained; never use `down -v` or prune unrelated resources.

Authentication failure: restore the password for that owned volume or select a new project/port; no implicit password reset/deletion. Port collision: choose an unused port consistently in the Python/Compose environment; do not kill its owner. Missing workload: run prepare. Offline missing cache: acquire online or import all four verified sources. Existing output/failed partial: retain it, inspect raw/failure markers, use a new root; automatic resume is unsupported. Wrong scope/missing/corrupted evidence: nonzero verification is correct, not a reason to edit raw. Declare source/config changes and rerun affected paired blocks. Only Công fixes core/scientific issues; Hậu reports/retests them.


S7 measured pilot:377.29s one-command/eight runs, full request parity PASS. Pilot-derived projection on the same host is68.29min raw execution +79.63min for three reader passes ≈147.91min, before other overhead. Budget3–4h for one full official invocation on a comparable otherwise idle host, then validate with Hậu's own pilot; this is not a guarantee or coverage of secondary traces/capacities/LFU. `reproduce` already generates and verifies everything. Standalone `aggregate`/`verify` commands are optional re-audits, not mandatory extra steps: current CLI aggregate performs4 raw reads and verify2, so another full aggregate can add substantial time. Working compressed forecast from the limited pilot is2,560,254,720B versus S5's2,496,002,725B; neither is an actual full matrix size. Minimum20GB for one full run/Git/ZIP workspace, recommend30GB when retaining another full independent run/clone and failed attempts. Classroom limit remains NOT VERIFIED; human confirmation is required before final submission.

### Verification scope

The public verify command defaults to completed evaluation. Use `--scope raw` explicitly for a read-only audit of a historical S6/RC1 or otherwise raw bundle. It checks run coverage and evidence, and reports `verified_raw`. Use `--scope completed --profile development` for a developed or pilot bundle with a version 2 evaluation receipt. Use `--scope official --profile core` for the publication gate. A core-profile completed audit uses that same official gate. See [the evaluation lifecycle](docs/EVALUATION.md#f12-verification-and-legacy-evidence).
