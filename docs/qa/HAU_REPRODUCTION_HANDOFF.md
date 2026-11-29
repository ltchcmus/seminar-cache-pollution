# Hậu's independent reproduction handoff

**Authorization: HOLD_PENDING_PUBLICATION_CONFIRMATION.** Begin only after Công approves execution and the required publication arrangement is confirmed. Use your own machine and a fresh public clone. The historical data archive is optional. The command below takes the launcher's default online path and prepares the pinned Twitter prefixes, source documents and workloads in an isolated directory.

## Acquire and run

Use Git, PowerShell 7.4+, CPython 3.12.5 and Docker Desktop with Linux containers and local Compose. Use one idle machine, at least 20 GB free (30 GB preferred), and close the dashboard and any other replay. Run in PowerShell after PR #3 is merged:

```powershell
git clone --branch main https://github.com/ltchcmus/seminar-cache-pollution.git cachepol-hau
Set-Location cachepol-hau
py -3.12 --version
git rev-parse 'seminar-v1.0.0^{commit}'
.\reproduce.ps1 -ConfirmOfficial
if ($LASTEXITCODE -ne 0) { throw 'Reproduction failed. Retain the attempt and its receipts.' }
```

Expect Python 3.12.5 and tag commit `229d327f4a4653891805eb81c3e95fc902a2afc4`. The launcher pins the tagged worktree and the dependency lock, verifies the complete plan and uses its own Compose project and volume. The full run is **380 runs, five repeats per condition and 21,840,000 request decisions** (360 SIM and 20 DB runs). Record the attempt ID and printed console paths. Preserve failed attempts separately. Restart the entire matrix into a new attempt if a prerequisite, replay or verifier fails. There is no resume.

## Verify and deliver

Set the following from the printed attempt ID. Run from the fresh clone. The CLI is invoked from the frozen worktree. The launcher already evaluates the bundle, and this separate official audit supports acceptance and delivery.

```powershell
$repo = (Get-Location).Path
$attempt = '<printed-attempt-id>'
$workspace = Join-Path $repo "data/s7-development/reproduction-workspaces/$attempt"
$evidenceRoot = Join-Path $repo "data/s7-development/official-staging/$attempt"
$sourceCheckout = Join-Path $workspace 'source'
$auditPython = Join-Path $workspace 'venv/Scripts/python.exe'
Push-Location -LiteralPath $sourceCheckout
try {
    & $auditPython -m measure verify --results $evidenceRoot --profile core --scope official
    if ($LASTEXITCODE -ne 0) { throw 'Independent reproduction evidence failed official verification.' }
} finally { Pop-Location }
$publicationBranch = 'research/hau-reproduction'
$publicationLane = 'reproduction/hau'
$proofFiles = @((Join-Path $workspace 'input-audit.json'), (Join-Path $workspace 'execution.log'))
```

Use the exact [delivery commands](CROSS_MACHINE_COMPARISON_PLAN.md#delivery-commands) with these variables. Add a short reproduction report to the handoff directory with machine specifications, run identity, package and PostgreSQL versions, source and plan digests, PASS/FAIL, receipt locations and any deviations. Keep all raw and derived artifacts and the original Git identity. Share the verified bundle location and inventory with Công and Thịnh. This bundle is independent reproduction evidence. Thịnh's canonical bundle determines the research headline.
