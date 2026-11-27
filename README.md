# Cache Pollution: Can Caching More Make Your Database Slower?

CSC13114 — Advanced Web Application Development. At a fixed total logical cache budget, how does bounded two-hit admission change backend reads versus admit-all LRU under unmodified and scan-injected Twitter read traces, and what are the p95 latency, recovery and memory trade-offs?

Baseline: LRU Admit-All (`lru_all`). Proposed: LRU + Bounded Two-hit Admission (`lru_twohit`), reserving 10% of total logical budget for bounded ghost metadata. LFU (`lfu_all`) is supplementary. Primary dataset cluster052 for simulation/PostgreSQL, secondary cluster017 simulation; source details and reported prefix hashes in [docs/DATASET.md](docs/DATASET.md).

S0.1 complete: scaffold, G0 scientific contract/schema v2 frozen under explicit user decisions, verified test fixtures, existing isolated dependency environment. No cache engine, parser, simulator, HTTP service, benchmark runner or research measurements yet. Read [approved decisions](docs/CONTRACT_DECISIONS.md), [schema definitions](docs/SCHEMA.md) and [S0.1 report](docs/S01_REPORT.md) for the current freeze and evidence. The [S0 report](docs/S0_REPORT.md) retains the historical NO-GO, superseded by S0.1. Official measurements belong to Hậu after S7; the fixture oracle is developer verification only.

| Path | Purpose |
|---|---|
| src/cachepol/ | Core package initialization only |
| measure/ | Measurement package initialization and frozen scientific scenarios |
| tests/fixtures/ | Synthetic test inputs, expected results, byte hashes, counterexample |
| docs/ | Initial contracts, protocol, references, handoff, dataset specification, S0 audit/evidence |
| data/ | Future provenance and generated workloads; downloaded raw inputs excluded |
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

All commands below are **planned, not implemented or runnable research workflows in S0**. There are no implementation tests yet; `pytest` currently collects zero tests (exit 5).

```text
python -m pytest -q
python -m measure prepare
python -m measure smoke
python -m measure reproduce --profile core
python -m measure reproduce --profile core --offline
python -m measure aggregate --results results
python -m measure verify --results results
```

Future reproduction must perform pinned acquisition, deterministic workloads, sequential simulation and real PostgreSQL/HTTP replay, >=5 repeats, aggregation and coverage verification. No result is claimed until that workflow exists and runs. Docker Engine and Compose are checked in S0; project Compose/service configuration will be implemented at S4. PostgreSQL probe details and installed versions are in docs/s0/commands.json.

No GitHub remote has been created. After creating an **empty public** repository in the intended account, run these planned publication commands with its actual URL:

```text
git remote add origin <actual-public-repository-url>
git push -u origin main
```

Review staged files for secrets and dataset licensing before publication. Do not overwrite another repository. S0.1 stops at the local contract-freeze commit. S7 still requires real pilot, executable/data/machine freeze and later independent execution.
