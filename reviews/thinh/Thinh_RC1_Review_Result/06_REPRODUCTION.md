# Reproduce RC1 scientific QA

Use Git, CPython 3.12.5, Docker Compose and a host that can fetch the frozen wheels and the two trace prefixes. Place this review folder beside a new source clone or point `$review` at the extracted folder. Use unused project names, loopback ports and fresh output paths for further attempts. Existing outputs are immutable. The following PowerShell commands run from the parent workspace initially.

```powershell
$review = (Resolve-Path ./Thinh_RC1_Review_Result).Path
git clone https://github.com/ltchcmus/seminar-cache-pollution.git thinh-rc1-source
Set-Location thinh-rc1-source
git switch --detach seminar-rc1
git rev-parse 'seminar-rc1^{commit}'
git rev-parse HEAD
git status --porcelain
py -3.12 -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py --version
& $py -m pip --isolated install -r requirements.lock
& $py -m pip install -e . --no-deps --no-build-isolation
& $py -m pip check
$env:COMPOSE_PROJECT_NAME = 'cachepol-thinh-rc1-qa'
$env:CACHEPOL_DB_PORT = '55591'
& $py scripts/local_db.py init-env
docker compose config --quiet
docker compose up -d --wait postgres
& $py scripts/local_db.py init
& $py scripts/local_db.py health
& $py -m measure prepare
& $py scripts/verify_prepared_data.py --data-dir data --output data/s7-development/thinh-prepared.json
& $py -m measure reproduce --profile core --dry-run
& $py -m pytest -q --junitxml=data/s7-development/thinh-suite.xml
& $py -m measure smoke --output data/s7-development/thinh-smoke
& $py scripts/local_db.py seed
& $py scripts/local_db.py prewarm
& $py "$review/tests/http_demo.py"
docker compose stop postgres
```

The tested host obtained the CPython 3.12.5 Windows runtime from the versioned Python NuGet package. If the launcher lacks 3.12.5, use that runtime's `python.exe` for the venv step. The suite includes a controlled outage of its own PostgreSQL instance. Keep other QA traffic off this project while the suite or pilot runs.

## Independent expectations and local regressions

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
& $py -m pytest -q -p no:cacheprovider "$review/tests/test_inputs.py" "$review/tests/test_science.py" "$review/tests/test_boundaries.py"
& $py -m pytest -q -s -p no:cacheprovider "$review/reproducers/test_publication.py"
git apply --check "$review/reproducers/T-001.patch"
git apply --check "$review/reproducers/T-002.patch"
```

The regression command should fail both tests on RC1. Select one with `-k T001` or `-k T002`. T-001 reads tagged claims and recovery rows. T-002 operates on a disposable copy of an evaluated bundle. All expected policy outcomes, trace bytes, budget arithmetic and recovery windows are computed separately from the corresponding production implementations.

## Predeclared pilot

```powershell
$env:COMPOSE_PROJECT_NAME = 'cachepol-thinh-rc1-pilot'
$env:CACHEPOL_DB_PORT = '55592'
$pilot = 'data/s7-development/thinh-pilot'
& $py -m measure reproduce --profile pilot-paired --purpose pilot --offline --output $pilot
& $py scripts/check_pilot_parity.py --results $pilot --models data/s7-development/thinh-models --output data/s7-development/thinh-parity.json
& $py -m measure verify --results $pilot --profile development
$env:THINH_PILOT = $pilot
& $py -m pytest -q -s -p no:cacheprovider "$review/tests/test_pilot.py"
docker compose stop postgres
git status --porcelain
```

For the immutable historical control, point `THINH_PILOT` at `results/pilot/s7-rc1` and run the same audit. Count its test logic once when reporting distinct coverage. Raw wall times, timestamps, RSS and latencies will vary by run. Compare arithmetic and identities within each bundle. `evidence/pilot-files.csv` identifies the exact locally retained original files, sizes and digests.

## Linux offline regeneration

The cross-platform check ran in the official Linux `python:3.12.5-slim` image. Start from a disposable copy of the pinned source and its tracked metadata. Copy the four verified prefix files and their acquisition receipts into `data/raw/`. Install the same `requirements.lock`, run `python -m pip check`, then `PYTHONPATH=src:. python -m measure prepare --offline` from the root. `sha256sum data/workloads/*.csv data/normalized/*.csv` must match the 13 Windows hashes. The initial archive attempt omitted the correct schema path. The successful archive included `docs/schemas/`. See both Linux logs.
