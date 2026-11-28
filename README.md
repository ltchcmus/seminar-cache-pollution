# Cache Pollution: Can Caching More Make Your Database Slower?

CSC13114 — Advanced Web Application Development. At a fixed total logical cache budget, how does bounded two-hit admission change backend reads versus admit-all LRU under unmodified and scan-injected Twitter read traces, and what are the p95 latency, recovery and memory trade-offs?

Baseline: LRU Admit-All (`lru_all`). Proposed: LRU + Bounded Two-hit Admission (`lru_twohit`), reserving 10% of total logical budget for bounded ghost metadata. LFU (`lfu_all`) is supplementary. Primary dataset cluster052 for simulation/PostgreSQL, secondary cluster017 simulation; source details and reported prefix hashes in [docs/DATASET.md](docs/DATASET.md).

S1–S4 development implementations include cache policies, verified data/workloads, sequential simulation and a real PostgreSQL cache-aside HTTP application. See [S4 report](docs/S4_REPORT.md), [database setup](docs/DB_SETUP.md) and [service API](docs/SERVICE.md). G0 scientific contract/schema v2 remains frozen under the [approved decisions](docs/CONTRACT_DECISIONS.md) and [schema definitions](docs/SCHEMA.md). S4 only supplies developer QA/smoke evidence; official measurements belong to Hậu after S7. The historical [S0 report](docs/S0_REPORT.md) is superseded by later stage reports.

| Path | Purpose |
|---|---|
| src/cachepol/ | Policies, data preparation, simulator, PostgreSQL layer and HTTP service |
| measure/ | Measurement package initialization and frozen scientific scenarios |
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

The measurement/reproduction commands below remain **planned**, not implemented by S4:

```text
python -m measure prepare
python -m measure smoke
python -m measure reproduce --profile core
python -m measure reproduce --profile core --offline
python -m measure aggregate --results results
python -m measure verify --results results
```

Future reproduction must orchestrate pinned acquisition, deterministic workloads, sequential simulation and real PostgreSQL/HTTP replay, >=5 repeats, aggregation and coverage verification. PostgreSQL 16.15 image digest, healthcheck, fixed two-connection pool and local API have been verified in S4. Full 12000-request HTTP parity, timed pilot, benchmark CLI and statistical evaluation remain future stages. No development smoke latency is a research finding.

Repository: https://github.com/ltchcmus/seminar-cache-pollution. Development stages are committed/pushed separately on `feat/research-core`; no merge into main before the integration gate. Review staged files for secrets and licensing before publication. S7 still requires real pilot, executable/data/machine freeze and later independent execution. Passwords, PostgreSQL volumes, raw downloaded traces and large development outputs are not committed.
