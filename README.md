# Cache Pollution: Can Caching More Make Your Database Slower?

CSC13114 — Advanced Web Application Development. At a fixed total logical cache budget, how does bounded two-hit admission change backend reads versus admit-all LRU under unmodified and scan-injected Twitter read traces, and what are the p95 latency, recovery and memory trade-offs?

Baseline: LRU Admit-All (`lru_all`). Proposed: LRU + Bounded Two-hit Admission (`lru_twohit`), reserving 10% of total logical budget for bounded ghost metadata. LFU (`lfu_all`) is supplementary. Primary dataset cluster052 for simulation/PostgreSQL, secondary cluster017 simulation; source details and reported prefix hashes in [docs/DATASET.md](docs/DATASET.md).

S1–S6 development implementations include cache policies, verified data/workloads, simulation, real PostgreSQL HTTP application, serial HTTP replay, evaluation and independent evidence verification. See [S5 report](docs/S5_REPORT.md), [benchmark runbook](docs/BENCHMARK.md), [database setup](docs/DB_SETUP.md) and [service API](docs/SERVICE.md). G0 scientific contract/schema v2 remains frozen under the [approved decisions](docs/CONTRACT_DECISIONS.md) and [schema definitions](docs/SCHEMA.md). Current evidence is developer QA/development parity; official measurements belong to Hậu after S7. The historical [S0 report](docs/S0_REPORT.md) is superseded by later stage reports.

| Path | Purpose |
|---|---|
| src/cachepol/ | Policies, data preparation, simulator, PostgreSQL layer and HTTP service |
| measure/ | Prepare/smoke/reproduce CLI, paired execution plan, evaluation, figures, verification and frozen scenarios |
| tests/fixtures/ | Synthetic test inputs, expected results, byte hashes, counterexample |
| docs/ | Contracts, protocol, references, handoff, stage reports and compact developer evidence |
| data/ | Versioned provenance/index; raw/generated inputs and large development outputs ignored |
| results/ | Future immutable measured evidence, intentionally tracked |

Công owns all core source, architecture, algorithms, DB/backend, simulation, benchmark/evaluation tools, integration and technical tests. Hậu owns independent QA, official benchmark execution and reproduction. Thịnh owns literature review, report, slides, AI illustration/video, presentation and Facebook communication. No prior repository or implementation is reused.

The installed S0 interpreter is Python 3.12.5 (3.11 unavailable). Windows PowerShell setup, from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install -e . --no-deps --no-build-isolation
.\.venv\Scripts\python.exe docs/s0/verify_fixtures.py
.\.venv\Scripts\python.exe -m pip check
```

Use the explicit venv interpreter; activation is optional and does not require changing PowerShell execution policy. POSIX: use `python3.12 -m venv .venv` and `.venv/bin/python` for subsequent commands. Dependency lock verified on Windows/Python 3.12; other platforms are unverified. `requirements.in` is the dependency intent; `requirements.lock` pins the actual resolved environment including transitives. System Python remains unchanged.

Verified local S4 commands, from the repository root with Docker Desktop running:

```powershell
# First use only: generates an ignored local password; refuses to overwrite .env.
.\.venv\Scripts\python.exe scripts/local_db.py init-env
docker compose config --quiet
docker compose up -d --wait postgres
.\.venv\Scripts\python.exe scripts/local_db.py init
# Prepare S2 data first if data/workloads is absent; online/offline instructions in docs/WORKLOAD.md.
.\.venv\Scripts\python.exe scripts/local_db.py seed
.\.venv\Scripts\python.exe scripts/local_db.py prewarm
.\.venv\Scripts\python.exe scripts/serve.py --policy lru_all --budget 360473 --profile core --port 18084
```

The service uses one worker and loopback only. In another terminal, `Invoke-RestMethod http://127.0.0.1:18084/health` checks actual DB connectivity. Stop the service with Ctrl+C after requests finish, then `docker compose stop postgres`; the database volume is retained. Never run a volume-removal command against an existing database to resolve a password/configuration problem. Both DB conditions seed the same union of 6896 real/generated keys before either policy runs. See DB_SETUP.md for first-use/reuse, payload integrity and cleanup details.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_db.py tests/test_service.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_service_integration.py
.\.venv\Scripts\python.exe -m pytest -q
```

Integration/full tests require real PostgreSQL via this Compose project and fail if unavailable; they never silently skip or use a mock backend. The QA outage test stops/restarts only this project's PostgreSQL, so run these tests without a concurrent app/benchmark. Unit tests use isolated doubles. Development-only capture command (fresh output/evidence paths required):

```text
python scripts/check_service_development.py --output-dir data/s4-development/my-qa --evidence-path data/s4-development/my-qa-evidence.json
```

Verified S5 commands (use fresh output paths):

```text
python -m measure prepare
python -m measure prepare --offline
python -m measure smoke --sim-only --output data/s5-development/NEW_SIM_SMOKE
python -m measure smoke --output data/s5-development/NEW_HTTP_SMOKE
python -m measure reproduce --profile core --dry-run
python -m measure reproduce --profile development --purpose development --offline --output data/s5-development/NEW_EXECUTION
```

Core dry-run lists **360 SIM +20 DB runs**, five repeats per condition/policy, without replay/output creation. Development is explicitly a separate two-run profile with unchanged 60000/12000 lengths; four full 12000-request DB parity conditions were also validated in S5. The full official matrix has not been run. All raw logs retain every request with lossless gzip/logical+stored checksums. Read BENCHMARK.md before execution: serial scheduling, reset/prewarm, timeouts, failure preservation, disk requirements and no implicit resume.

After S7 authorization, the official execution syntax is `python -m measure reproduce --profile core --purpose official --offline --output results/NEW_EXPERIMENT`; it requires a clean candidate/new root and performs execution plus evaluation/verification. The following commands require complete official core evidence by default; use `--profile development` for development roots:

```text
python -m measure aggregate --results results
python -m measure verify --results results
```

S5 orchestrates preparation, the complete prepublished paired plan, sequential simulation and actual HTTP/PostgreSQL replay. PostgreSQL16.15, fixed pool/single worker and full DB-length parity are verified. Timed pilot/candidate freeze and independent official execution remain future gates. S6 supplies aggregation, matched recovery and evidence verification. No development latency is a research finding. Draft handoff requirements/runtime/storage estimates are in BENCHMARK.md and S5_REPORT.md; do not reduce scenarios/repeats or omit raw evidence.

Repository: https://github.com/ltchcmus/seminar-cache-pollution. Development stages are committed/pushed separately on `feat/research-core`; no merge into main before the integration gate. Review staged files for secrets and licensing before publication. S7 still requires real pilot, executable/data/machine freeze and later independent execution. Passwords, PostgreSQL volumes, raw downloaded traces and large development outputs are not committed.


## S6 evaluation

Statistical exports, matched-control recovery, headless figures and independent evidence checks are implemented. Official core defaults require all 380 runs and an official clean candidate; development never passes that gate. No official matrix has been run in S6.

```powershell
.venv/Scripts/python.exe -m measure reproduce --profile development --purpose development --offline --output data/s6-development/cli-01
.venv/Scripts/python.exe -m measure aggregate --results data/s6-development/cli-01 --profile development
.venv/Scripts/python.exe -m measure verify --results data/s6-development/cli-01 --profile development
.venv/Scripts/python.exe -m measure plots --results data/s6-development/cli-01 --profile development
```

Use a fresh output path for each execution. Omit `--offline` to acquire the pinned inputs on a fresh clone. Docker Desktop and the pinned Python environment are prerequisites; the CLI prepares data and starts its owned database/API. See [EVALUATION.md](docs/EVALUATION.md) for units, Type 7 IQR, per-run nearest-rank latency, paired signs, censored recovery, verification limits, output schemas and publication plan. `summary.csv`, `phase_windows.csv`, `claims.csv`, `evaluation/`, `figures/` and `verification.json` are the result entry points. [S6_REPORT.md](docs/S6_REPORT.md) records actual checks and development scope; Hậu's independent QA and official measurement remain later gates.


A complete small real DB development collection is included for immediate audit after cloning:

```text
python -m measure verify --results results/development/s6-db-parity --profile development
```

This reads four historical full DB runs, requires no live database for verification, and explicitly cannot pass official core coverage.
