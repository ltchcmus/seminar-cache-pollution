# Thịnh's canonical benchmark and analysis handoff

**Authorization: HOLD_PENDING_PUBLICATION_CONFIRMATION.** Begin after Công approves execution and the required publication arrangement is confirmed. This is the predesignated canonical measurement, independent of Hậu's reproduction. Use your own idle machine. The frozen source, settings and full matrix apply regardless of outcome.

## Fresh source, inputs and database preflight

Run the following in PowerShell 7.4+ on Windows after installing Git, CPython **3.12.5** and Docker Desktop with local Linux containers and Compose. Close the dashboard and competing jobs. Allow 20 GB minimum, preferably 30 GB. Use the public Twitter inputs. Keep the prior console output, attempt and volumes if anything fails.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
git clone --branch main https://github.com/ltchcmus/seminar-cache-pollution.git cachepol-thinh
Set-Location cachepol-thinh
$repo = (Get-Location).Path
git fetch origin tag seminar-v1.0.0
git checkout --detach seminar-v1.0.0
if ((git rev-parse 'seminar-v1.0.0^{commit}') -ne '229d327f4a4653891805eb81c3e95fc902a2afc4') { throw 'Frozen SHA mismatch.' }
if ((py -3.12 -c 'import platform; print(platform.python_implementation(),platform.python_version())') -ne 'CPython 3.12.5') { throw 'Install exact CPython 3.12.5.' }
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip --isolated install -r requirements.lock
.venv/Scripts/python.exe -m pip --isolated install -e . --no-deps --no-build-isolation
.venv/Scripts/python.exe -m pip check
$fingerprintCode = 'import hashlib; from cachepol.execution import environment; from cachepol.storage import canonical_json; print(hashlib.sha256(canonical_json(environment()["source_sha256"])).hexdigest())'
if ((.venv/Scripts/python.exe -c $fingerprintCode) -ne '9244d9de217d84295fb11c3715b794275321dde51285ee23d95dc4103270a483') { throw 'Frozen executable fingerprint mismatch.' }
$attempt = 'thinh-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '-' + [Guid]::NewGuid().ToString('N').Substring(0,8)
$workspace = Join-Path $repo "data/s7-development/thinh-workspaces/$attempt"
$inputs = Join-Path $workspace 'inputs'
$evidenceRoot = Join-Path $repo "data/s7-development/official-staging/$attempt"
if ((Test-Path -LiteralPath $workspace) -or (Test-Path -LiteralPath $evidenceRoot)) { throw 'Attempt path already exists.' }
New-Item -ItemType Directory -Path $workspace | Out-Null
.venv/Scripts/python.exe -m measure prepare --data-dir $inputs
.venv/Scripts/python.exe scripts/verify_prepared_data.py --data-dir $inputs --output (Join-Path $workspace 'input-audit.json')
$expectedPlan = '3b1ab01ac121a29ea4cfd26ad005aa3edd5e62d0cf5bb1101babc9f545732d94'
$planCode = 'import hashlib, sys; from pathlib import Path; from cachepol.storage import canonical_json; from measure.runner import load_plan; print(hashlib.sha256(canonical_json(load_plan(Path(sys.argv[1]), "core")[0])).hexdigest())'
if ((.venv/Scripts/python.exe -c $planCode $inputs) -ne $expectedPlan) { throw 'Frozen core plan mismatch.' }
if ((docker info --format '{{.OSType}}') -ne 'linux') { throw 'Use Docker Desktop Linux containers.' }
docker compose version
$env:COMPOSE_PROJECT_NAME = "cachepol-$attempt".ToLowerInvariant()
$listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
try { $listener.Start(); $env:CACHEPOL_DB_PORT = [string]$listener.LocalEndpoint.Port } finally { $listener.Stop() }
.venv/Scripts/python.exe scripts/local_db.py init-env
docker compose config --quiet
docker compose up -d --wait postgres
.venv/Scripts/python.exe scripts/local_db.py init
$health = .venv/Scripts/python.exe scripts/local_db.py health | ConvertFrom-Json
if (-not $health.healthy) { throw 'PostgreSQL not healthy.' }
if ((docker compose exec -T postgres psql -U cachepol -d cachepol -Atc 'SHOW server_version_num') -ne '160015') { throw 'Expected PostgreSQL 16.15.' }
```

Use a fresh shell without conflicting `CACHEPOL_`, `COMPOSE_`, `PYTHONPATH` or remote Docker overrides. Confirm Linux Engine mode, healthy PostgreSQL 16.15, enough disk, quiet host, release hashes and a clean worktree. Measure startup and environment using the [official runbook](OFFICIAL_BENCHMARK_RUNBOOK.md). Use the frozen driver to seed and prewarm its DB runs. A DB startup or port collision is a failed preflight. Change only the attempt's own resources and preserve the previous volume.

## Canonical official execution and F4

Use the same shell and the original CLI. A passing run has **380 runs**, five repeats per condition, **21,840,000 decisions** (21,600,000 SIM plus 240,000 DB) and official evaluation receipts. Keep stdout and every raw artifact. Ctrl+C interrupts the attempt. On failure preserve the directory and receipts and use a new project and output root for a full restart.

```powershell
if ((git status --porcelain) -or (Test-Path -LiteralPath $evidenceRoot)) { throw 'Require clean tag and fresh output root.' }
try {
    .venv/Scripts/python.exe -m measure reproduce --profile core --purpose official --offline --data-dir $inputs --output $evidenceRoot |
        Tee-Object -FilePath (Join-Path $workspace 'execution.log')
} finally { docker compose stop postgres }
.venv/Scripts/python.exe -m measure verify --results $evidenceRoot --profile core --scope official
```

The independently audited official bundle is the canonical input to [F4](F4_ANALYSIS_PLAN.md). Use its complete summary, per-run rows, paired effects, recovery windows, censored counts, claims and figures. Recheck against immutable raw artifacts. Report median, spread, units, sample count and evidence paths for each claim, including neutral or unfavorable findings. Put the F4 report in the handoff directory, outside the immutable evidence root. Identify the exact canonical attempt and all limitations. Do not pool Hậu's timings or repeat data with this experiment.

## Publish verified evidence

From the measurement checkout, set the variables below and use the [delivery commands](CROSS_MACHINE_COMPARISON_PLAN.md#delivery-commands).

```powershell
$sourceCheckout = $repo
$auditPython = Join-Path $repo '.venv/Scripts/python.exe'
$publicationBranch = 'research/thinh-official-results'
$publicationLane = 'official/thinh'
$proofFiles = @((Join-Path $workspace 'input-audit.json'), (Join-Path $workspace 'execution.log'))
```

Deliver the verified complete bundle, full inventory, frozen SHA, plan and machine-session identity, official verifier receipt, input audit and F4 report to Công. Identify the accepted attempt and location for submission. If this canonical attempt fails, record it and investigate. A successful reproduction bundle does not automatically become the canonical result.
