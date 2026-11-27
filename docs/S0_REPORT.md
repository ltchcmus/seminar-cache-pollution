# S0 initialization report

Date: 2026-11-27, Asia/Saigon. Owner context: Công. Only S0 was authorized and performed. This is technical developer evidence, not independent QA or research measurement.

## 1. Project directory

`seminar-cache-pollution/`, sibling of the supplied `Cache_Pollution_Research_Kit_V4/` directory under SEMINAR_F4. The pre-existing target folder was empty; no prior Git repository or implementation existed. The source Kit was not modified. No old repository was cloned/fetched.

## 2. Repository structure

```text
seminar-cache-pollution/
  .gitattributes  .gitignore
  README.md  AI-LOG.md  pyproject.toml
  requirements.in  requirements.lock
  src/cachepol/__init__.py
  measure/__init__.py  scenarios.json
  tests/__init__.py
  tests/fixtures/
    README.md  SHA256.json  fixture.json
    normalized.csv  workload.csv  expected.json  raw_example.json
    counterexample.csv  counterexample.json
  docs/
    CONTRACT.md  CONTRACT_AUDIT.md  EXPERIMENT_PROTOCOL.md
    REFERENCES.md  HANDOFF_CONTRACT.md
    DATASET.md  DATASET_HANDOFF.md  S0_REPORT.md
    s0/
      verify_fixtures.py  fixture_verification.json
      kit_checksums.json  contract_provenance.json
      install.txt  commands.json  environment.json
  data/.gitkeep
  results/.gitkeep
```

Local `.venv/` and editable-install metadata are ignored. No CLI __main__, core algorithms, parser, simulator, service, benchmark runner, compose configuration or production tests were implemented. The slow list oracle under docs/s0 is restricted to fixture verification and never imports production policies.

## 3–4. Branch, commit and Git status

Initialized local branch `main`. The initial commit includes this report; obtain its exact SHA with `git log -1 --format=%H -- docs/S0_REPORT.md` (a commit cannot embed its own SHA). The final user-facing response records the actual SHA and post-commit status. No remote is configured; nothing was pushed. Author identity uses the existing Git configuration, with no global configuration changes.

README documents planned commands to add an actual newly created empty public repository URL and push main. No remote repository was created automatically.

## 5–6. Contract audit and decisions

All 37 files listed by the Kit SHA256 inventory match exactly. `docs/s0/kit_checksums.json` records source hashes. `contract_provenance.json` records established reference files and proves scenarios.json is byte-for-byte unchanged. Only obsolete administrative precedence language and reference paths were adjusted; references now distinguish inherited verification from local S0 verification.

See CONTRACT_AUDIT.md for nine findings with locations, severity and proposed minimal resolutions. Main unresolved issues:

- A02: protocol recovery window 1000 versus DB config 200. Recommend documenting layer-specific 1000/200, awaiting approval.
- A03: admission/reject counter behavior for duplicate completion and bypass needs explicit agreement before S1 counter freeze.
- A04: numeric minimum-budget rule and exact seeded sampling recipe need declaration before S2 generation.
- A05: snapshot resident-key visibility and phase-local peak accounting need agreement before S1/S3.
- A06: client send-to-completion versus true server service timing needs explicit naming/instrumentation before S5.

API signatures, equal total logical budget, 10% ghost reserve, resident/ghost costs, duplicate-memory prevention, read-only snapshot, deterministic workload identity, raw schemas, control-matched recovery, pinned provenance and planned CLI are preserved. No scientific change or group signoff is assumed. Normalized prefixed fixture keys intentionally map to one-byte workload keys and must not be used directly with one-byte memory expectations.

## 7. Fixture verification

Independent oracle checks exact-byte SHA256 for eight fixture files, original full hit vectors, final resident ordering, resident evictions, phase counters, warmup exclusion, CSV/JSON row identity, source mapping, raw request counters and artificial nearest-rank timing arithmetic. Counterexample has both CSV and expected JSON and is also replayed independently. Full actual output: docs/s0/fixture_verification.json.

| Fixture | Policy | All misses | All hits | Misses excluding warmup | Resident evictions |
|---|---|---:|---:|---:|---:|
| Original, B=2500, payload=1024 | lru_all | 6 | 4 | 5 | 4 |
| Original, B=2500, payload=1024 | lru_twohit | 6 | 4 | 4 | 0 |
| aabbaabb, B=2200, payload=1024 | lru_all | 2 | 6 | N/A | 0 |
| aabbaabb, B=2200, payload=1024 | lru_twohit | 8 | 0 | N/A | 3 |

One-byte resident entry is 1089 B, ghost entry 33 B. At B=2200 LRU holds two entries (2178 B); two-hit reserves 220 B, leaving 1980 B, so only one resident fits. This is the preflight counterexample mechanism, not a reported research effect. Oracle counters concern serial fixtures only; they do not resolve concurrent duplicate completion.

Workload SHA256: `bfc121696781700a577c2a72aa9ae28ea4fde0b56869cff2b10809d3fa6999ce`, matching both raw_example run references. Original fixture/normalized/expected/raw files retain supplied bytes. The fixture README is adapted to this repository and explicitly distinguishes fabricated unit-test timing from real evidence. No fixture artifact was put under results/raw.

## 8–9. Python and dependencies

Git 2.46.1.windows.1. Available interpreter: CPython 3.12.5, Windows amd64; `py -0p` exposes only 3.12. Python 3.11 is unavailable, so the permitted 3.12 option was used and package metadata restricts the current environment to 3.12. Dedicated `.venv/`; pip 24.2. No global packages were installed.

Installed real versions, pinned including transitives and build tools in requirements.lock:

| Role | Package/version |
|---|---|
| Tests | pytest 9.2.0 |
| HTTP server | FastAPI 0.165.0, Uvicorn 0.54.0 |
| PostgreSQL | psycopg 3.3.9, psycopg-binary 3.3.9, psycopg-pool 3.3.3 |
| HTTP replay client | httpx 0.29.0 |
| Statistics/data | NumPy 2.5.5, pandas 3.1.1 |
| Plotting | matplotlib 3.11.2 |
| Resource measurement / bounded decompression | psutil 7.2.2, zstandard 0.25.0 |
| Build | setuptools 80.9.0, wheel 0.48.0 |

Initial installation, locked reinstallation, editable package installation, pip check and all named imports succeeded. This verifies packaging/imports, not future API implementation compatibility. No implementation tests exist: pytest collects zero tests and exits **5**, explicitly not PASS. Fixture verification is a separate actual check with exit 0.

## 10. Docker and PostgreSQL readiness

Docker Desktop server 4.82.0; Docker Engine/client 29.6.1, Linux containers; Compose v5.3.0. Engine responds successfully. Native psql/pg_isready are unavailable on PATH and no host 5432 listener was found during initial inspection. The existing local image supplies PostgreSQL 16.15:

`postgres@sha256:cf78e76683b9ca8c5733cbbdce6c9262b45b6767934dd0a95e671f9a0fc20685`

A temporary `cachepol-s0-pg-probe` container used network none, tmpfs database storage, no host port and no persistent volume. Actual pg_isready succeeded and SQL SELECT version() returned PostgreSQL 16.15. This was an environment probe, not a cache application or benchmark. It was stopped and removed after inspection. No unrelated containers/volumes were changed. Future S4 project service/compose configuration remains unimplemented.

Initial C: free space approximately 81.40 GiB; exact post-install bytes/platform/time are recorded in docs/s0/environment.json. Windows venv and editable installation work through explicit interpreter paths without activation-policy changes. Linux PostgreSQL image ran successfully through Docker Desktop.

## 11. Actual commands and exit statuses

Full command arguments, exact outputs and exit codes for repeated verification are in docs/s0/commands.json. Initial package-install output is retained in install.txt. Here `V` denotes `.venv/Scripts/python.exe` from project root, not a shell variable required by the commands.

| Actual command/check | Exit |
|---|---:|
| git --version; py -0p; python --version (separate commands) | 0 each |
| py -3.12 -m venv .venv | 0 |
| V -m pip install -r requirements.in | 0 |
| V -m pip freeze --all (used to write lock) | 0 |
| V -m pip install -r requirements.lock | 0 |
| V -m pip install -e . --no-deps --no-build-isolation | 0 |
| V -m pip check | 0 |
| V -c (all named package imports and version listing) | 0 |
| V docs/s0/verify_fixtures.py | 0 |
| V -m pytest -q | 5 — no tests collected |
| docker version; docker compose version (separate commands) | 0 each |
| docker run --rm --network none postgres:16-alpine postgres --version | 0 |
| docker image inspect postgres:16-alpine --format '{{json .RepoDigests}}' | 0 |
| docker run --detach --rm --network none --name cachepol-s0-pg-probe --tmpfs /var/lib/postgresql/data -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16-alpine | 0 |
| docker exec cachepol-s0-pg-probe pg_isready -U postgres | 0 |
| docker exec cachepol-s0-pg-probe psql -U postgres -Atc 'SELECT version()' | 0 |
| docker stop cachepol-s0-pg-probe | 0 |
| git init -b main | 0 |
| git check-ignore .venv/Scripts/python.exe .env data/raw/cluster052 | 0 — excluded |
| git check-ignore results/raw/sim/example/lru_all/run_1.json | 1 — correctly not excluded |

Initial `git -C seminar-cache-pollution rev-parse --show-toplevel` reported "not a git repository" because the folder was not yet initialized. Its individual exit code was not retained in that initial composite PowerShell inspection; the composite command ended 0. Git staging, staged-whitespace check, initial commit and final status/SHA inspection are performed after this report is written and recorded in the final user-facing handoff.

## 12. Dataset readiness

Read Thịnh's DATASET_HANDOFF.md; exact source URLs, commit, 8 MiB byte ranges, reported checksums, format and acquisition limits recorded in DATASET.md. Raw prefixes/profile/probe were not handed off in this workspace. No official trace was downloaded in S0 and copied checksums are not represented as locally recomputed. Normalization/download/workload generation is S2. Availability, license verification, raw/normalized hashes and counts remain pending acquisition. No full archive download or silent source substitution.

## 13. Files created

The tree above enumerates all repository files created in S0, including scaffold, references, config, dependency intent/lock, fixtures, audit, provenance and actual environment logs. `.venv/` and generated ignored editable metadata are local environment artifacts only. All staged files are reviewed before the initial commit; `.gitignore` preserves measurement evidence under results/.

The initial staged whitespace check exited 1 on CRLF in newly generated byte-preserved JSON/CSV. New text was normalized to LF, fixture/provenance inventories refreshed and the oracle rerun with exit 0. Original Kit fixture data bytes were preserved. Final staged whitespace/checkout checks are recorded in the final handoff.

## 14–15. Blockers, limitations and verdict

**S0 verdict: NO-GO for an unconditional scientific-contract freeze**, due to unresolved A02–A06. Repository initialization, environment readiness and serial fixture verification are complete. The proposed minimal resolutions are reviewable in CONTRACT_AUDIT.md. Docker is operational; this is not a Docker blocker. Dataset acquisition is intentionally deferred to S2, not an S0 failure.

No human scientific signoff, production implementation, implementation test PASS, official run, independent QA, remote publication or S1 progress is claimed. Installed pins were verified only on this Windows/Python environment; cross-platform installation, HTTP/DB integration and clean-clone research reproduction remain future stages. Stop at S0 and return the actual local commit/status.
