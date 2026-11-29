#Requires -Version 7.4
[CmdletBinding()]
param(
    [switch]$ConfirmOfficial,
    [string]$PythonExe,
    [string]$CachePath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$PSNativeCommandArgumentPassing = 'Standard'

if (-not $ConfirmOfficial) {
    throw 'Official replay requires -ConfirmOfficial after the owner has approved execution and the publication arrangement.'
}

$repo = $PSScriptRoot
$tagName = 'seminar-v1.0.0'
$commit = '229d327f4a4653891805eb81c3e95fc902a2afc4'
$tagObject = 'f209b67fbdb978a54d171c091aad71b27a0ff38a'
$fingerprint = '9244d9de217d84295fb11c3715b794275321dde51285ee23d95dc4103270a483'
$lockHash = '2be5e2f9063246054d61fd3d4109b821eb2d2c8f17fa7d9d27c467e736958756'
$configHash = 'e35a9214b289e88173602f7391671e94b90411c473292ff3d7e1b6cb81314f2e'
$planHash = '3b1ab01ac121a29ea4cfd26ad005aa3edd5e62d0cf5bb1101babc9f545732d94'

function Invoke-Checked {
    param([string]$Exe, [string]$Stage, [string[]]$Argv)
    & $Exe @Argv
    if ($LASTEXITCODE -ne 0) {
        throw "$Stage failed with exit code $LASTEXITCODE."
    }
}

function Get-Application {
    param([string]$Name, [string]$Hint)
    $found = Get-Command -Name $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $found) { throw $Hint }
    return $found.Source
}

function Read-Receipt {
    param([string]$Root, [string]$Relative)
    $path = Join-Path $Root $Relative
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing receipt: $Relative" }
    return Get-Content -LiteralPath $path -Raw | ConvertFrom-Json -AsHashtable
}

function New-LocalParent {
    param([string]$Root, [string[]]$Names)
    $path = $Root
    foreach ($name in $Names) {
        $path = Join-Path $path $name
        if (Test-Path -LiteralPath $path) {
            $item = Get-Item -LiteralPath $path -Force
            if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Use a regular local directory: $path"
            }
        } else {
            [IO.Directory]::CreateDirectory($path) | Out-Null
        }
    }
    return $path
}

function Get-TcpPort {
    $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
    try {
        $listener.Start()
        return ([Net.IPEndPoint]$listener.LocalEndpoint).Port
    } finally {
        $listener.Stop()
    }
}

$previous = @{}
$envCaptured = $false
$drop = '^(COMPOSE_|CACHEPOL_|DOCKER_|GIT_|PYTHON|PIP_|VIRTUAL_ENV$)'
$gate = $null
$locked = $false
$atCheckout = $false
$ownedDb = $false
$workspace = $null
$output = $null
$exitCode = 1

try {
    if (-not $IsWindows) { throw 'Use PowerShell 7.4 or later (pwsh) on a Windows host.' }
    $gate = [Threading.Mutex]::new($false, 'Local\CachePollutionOfficialReproduction')
    $locked = $gate.WaitOne(0)
    if (-not $locked) { throw 'An official launcher is already active in this Windows session.' }

    foreach ($entry in Get-ChildItem Env:) {
        if ($entry.Name -match $drop) {
            $previous[$entry.Name] = $entry.Value
        }
    }
    $envCaptured = $true
    foreach ($name in $previous.Keys) { [Environment]::SetEnvironmentVariable($name, $null, 'Process') }
    $env:PYTHONUTF8 = '1'
    $git = Get-Application 'git' 'Install Git for Windows and add git.exe to PATH.'
    $docker = Get-Application 'docker' 'Install Docker Desktop with Linux containers and Docker Compose.'
    $baseArgs = @()
    if ($PythonExe) {
        $basePython = Get-Application $PythonExe 'The supplied -PythonExe was not found.'
    } else {
        $basePython = Get-Application 'py' 'Install CPython 3.12.5 and the Windows Python Launcher, or supply -PythonExe.'
        $baseArgs = @('-3.12')
    }
    $versionCode = 'import platform; print(platform.python_implementation(), platform.python_version())'
    $version = (Invoke-Checked $basePython 'Python version check' ($baseArgs + @('-c', $versionCode)) | Out-String).Trim()
    if ($version -ne 'CPython 3.12.5') {
        throw "The frozen source requires CPython 3.12.5. Detected: $version. Use -PythonExe for an exact installation."
    }
    if ($CachePath) {
        $cache = Get-Item -LiteralPath $CachePath
        if (-not $cache.PSIsContainer) { throw '-CachePath must be an existing prepared cache directory.' }
        $cacheRoot = $cache.FullName
    }

    $active = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" |
        Where-Object { $_.CommandLine -match '(\bdashboard\.server\b|\breproduce\s+--profile\b)' -and
                       $_.CommandLine -notmatch '\s--dry-run(\s|$)' }
    if ($active) { throw 'Close the dashboard and stop its jobs, or wait for the other benchmark to finish.' }

    $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($repo))
    if ($drive.AvailableFreeSpace -lt 20000000000) { throw 'The repository drive needs at least 20 GB free.' }
    if ($drive.AvailableFreeSpace -lt 30000000000) { Write-Warning '30 GB free is recommended when retaining attempts and packaging.' }
    $context = (Invoke-Checked $docker 'Resolve active Docker context' @('context','show') | Out-String).Trim()
    $endpoint = (Invoke-Checked $docker 'Docker context check' @('context','inspect','--format','{{.Endpoints.docker.Host}}',$context) | Out-String).Trim()
    if ($endpoint -notlike 'npipe:////./pipe/*') { throw 'Select a local Docker Desktop context before reproducing.' }
    $env:DOCKER_CONTEXT = $context
    $engine = (Invoke-Checked $docker 'Docker Engine check; start Docker Desktop if unavailable' @('info','--format','{{.OSType}}') | Out-String).Trim()
    if ($engine -ne 'linux') { throw 'Switch Docker Desktop to Linux containers.' }
    Invoke-Checked $docker 'Docker Compose check' @('compose','version') | Out-Host

    $ref = "refs/tags/$tagName"
    $localTag = (Invoke-Checked $git 'Check local release tag' @('-C',$repo,'tag','--list',$tagName) | Out-String).Trim()
    if (-not $localTag) {
        Invoke-Checked $git 'Fetch the frozen release tag' @('-C',$repo,'fetch','origin','tag',$tagName) | Out-Host
    }
    $tagSha = (Invoke-Checked $git 'Resolve annotated release tag' @('-C',$repo,'rev-parse','--verify',$ref) | Out-String).Trim()
    $peeled = (Invoke-Checked $git 'Resolve release commit' @('-C',$repo,'rev-parse','--verify',"$ref^{commit}") | Out-String).Trim()
    if ($tagSha -ne $tagObject -or $peeled -ne $commit) { throw 'Frozen tag identity mismatch. Preserve the existing tag and investigate.' }

    $id = '{0}-{1}' -f [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ'), [Guid]::NewGuid().ToString('N')
    $workParent = New-LocalParent $repo @('data','s7-development','reproduction-workspaces')
    $outputParent = New-LocalParent $repo @('data','s7-development','official-staging')
    $workspace = Join-Path $workParent $id
    $output = Join-Path $outputParent $id
    if ((Test-Path -LiteralPath $workspace) -or (Test-Path -LiteralPath $output)) { throw 'Output or workspace already exists. Use a new attempt.' }
    [IO.Directory]::CreateDirectory($workspace) | Out-Null
    $checkout = Join-Path $workspace 'source'
    $inputs = Join-Path $workspace 'inputs'
    $venv = Join-Path $workspace 'venv'
    $log = Join-Path $workspace 'execution.log'
    Write-Host "Attempt: $id"
    Write-Host "Workspace: $workspace"
    Write-Host "Evidence output: $output"

    Invoke-Checked $git 'Create isolated detached worktree' @('-C',$repo,'worktree','add','--detach',$checkout,$commit) | Out-Host
    Push-Location -LiteralPath $checkout
    $atCheckout = $true
    if ((Invoke-Checked $git 'Check worktree HEAD' @('rev-parse','HEAD') | Out-String).Trim() -ne $commit) {
        throw 'Detached worktree commit mismatch.'
    }
    if ((Get-FileHash -LiteralPath 'requirements.lock' -Algorithm SHA256).Hash -ne $lockHash -or
        (Get-FileHash -LiteralPath 'measure/scenarios.json' -Algorithm SHA256).Hash -ne $configHash) {
        throw 'Frozen dependency lock or scientific configuration mismatch.'
    }
    Invoke-Checked $basePython 'Create attempt-local environment' ($baseArgs + @('-m','venv',$venv)) | Out-Host
    $py = Join-Path $venv 'Scripts/python.exe'
    Invoke-Checked $py 'Install pinned dependencies' @('-m','pip','--isolated','install','-r','requirements.lock') | Out-Host
    Invoke-Checked $py 'Install frozen project' @('-m','pip','--isolated','install','-e','.','--no-deps','--no-build-isolation') | Out-Host
    Invoke-Checked $py 'Check dependencies' @('-m','pip','check') | Out-Host
    $auditCode = @'
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from cachepol.execution import environment
from cachepol.storage import canonical_json

pins = dict(line.split('==') for line in Path('requirements.lock').read_text().splitlines()
            if '==' in line and not line.startswith('#'))
if len(pins) != 47 or any(version(name) != pin for name, pin in pins.items()):
    raise SystemExit('Installed packages differ from the 47 frozen pins.')
env = environment()
if env['python'] != '3.12.5' or env['code_worktree_dirty']:
    raise SystemExit('Frozen runtime or clean-source check failed.')
print(sha256(canonical_json(env['source_sha256'])).hexdigest())
'@
    $actual = (Invoke-Checked $py 'Check frozen source and installed pins' @('-c',$auditCode) | Out-String).Trim()
    if ($actual -ne $fingerprint) { throw 'Executable source fingerprint mismatch.' }

    $prepare = @('-m','measure','prepare','--data-dir',$inputs)
    if ($CachePath) { $prepare += @('--offline','--import-cache',$cacheRoot) }
    Invoke-Checked $py 'Prepare pinned data; check cache and source connectivity' $prepare | Out-Host
    Invoke-Checked $py 'Audit dataset, descriptors and workloads' @('scripts/verify_prepared_data.py','--data-dir',$inputs,
        '--output',(Join-Path $workspace 'input-audit.json')) | Out-Host
    $planCode = 'import hashlib, sys; from pathlib import Path; from measure.runner import load_plan; from cachepol.storage import canonical_json; print(hashlib.sha256(canonical_json(load_plan(Path(sys.argv[1]), "core")[0])).hexdigest())'
    $actualPlan = (Invoke-Checked $py 'Check deterministic core plan without replay' @('-c',$planCode,$inputs) | Out-String).Trim()
    if ($actualPlan -ne $planHash) { throw 'The prepared data did not produce the verified 380-run plan.' }

    $env:COMPOSE_PROJECT_NAME = "cachepol-f3-$id".ToLowerInvariant()
    $env:CACHEPOL_DB_PORT = [string](Get-TcpPort)
    Write-Host "Owned Compose project: $env:COMPOSE_PROJECT_NAME on 127.0.0.1:$env:CACHEPOL_DB_PORT"
    Invoke-Checked $py 'Create ignored local database settings' @('scripts/local_db.py','init-env') | Out-Host
    Invoke-Checked $docker 'Validate isolated Compose configuration' @('compose','config','--quiet') | Out-Host
    $ownedDb = $true
    Invoke-Checked $docker 'Start isolated PostgreSQL; check the owned project and port on failure' @('compose','up','-d','--wait','postgres') | Out-Host
    Invoke-Checked $py 'Initialize database schema' @('scripts/local_db.py','init') | Out-Host
    $health = (Invoke-Checked $py 'Check database readiness' @('scripts/local_db.py','health') | Out-String) |
        ConvertFrom-Json -AsHashtable
    if ($health.healthy -ne $true) { throw 'PostgreSQL did not report healthy.' }
    $pgVersion = (Invoke-Checked $docker 'Read PostgreSQL server version' @('compose','exec','-T','postgres',
        'psql','-U','cachepol','-d','cachepol','-Atc','SHOW server_version_num') | Out-String).Trim()
    if ($pgVersion -ne '160015') { throw "Unexpected PostgreSQL server version number: $pgVersion." }

    $status = (Invoke-Checked $git 'Check worktree cleanliness' @('status','--porcelain') | Out-String).Trim()
    if ($status -or (Test-Path -LiteralPath $output)) { throw 'Worktree is dirty or the output root already exists.' }

    Write-Host 'Official core: 360 SIM + 20 DB runs; five repeats; 21,840,000 request decisions.'
    Invoke-Checked $py 'Official replay, aggregation, figures and verification' @('-m','measure','reproduce',
        '--profile','core','--purpose','official','--offline','--data-dir',$inputs,'--output',$output) |
        Tee-Object -FilePath $log | Out-Host

    $experiment = Read-Receipt $output 'manifests/experiment.json'
    $execution = Read-Receipt $output 'manifests/execution.json'
    $evaluation = Read-Receipt $output 'manifests/evaluation.json'
    $verification = Read-Receipt $output 'verification.json'
    $runCount = @(Get-ChildItem -LiteralPath (Join-Path $output 'manifests') -File -Filter 'run_*.json').Count
    if ($experiment.purpose -ne 'official' -or $experiment.environment.commit -ne $commit -or
        $experiment.environment.code_worktree_dirty -ne $false -or $experiment.plan_sha256 -ne $planHash -or
        $experiment.plan.total_requests -ne 21840000 -or $experiment.plan.counts.sim -ne 360 -or $experiment.plan.counts.db -ne 20 -or
        $execution.status -ne 'ok' -or $execution.executed_runs -ne 380 -or $runCount -ne 380 -or
        $evaluation.evaluation_version -ne 2 -or $evaluation.status -ne 'evaluated' -or
        $evaluation.evaluator.commit -ne $commit -or $evaluation.evaluator.code_worktree_dirty -ne $false -or
        $evaluation.official_core_pass -ne $true -or $verification.official_core_pass -ne $true -or
        $verification.status -ne 'verified_official_core' -or $verification.verification_scope -ne 'official' -or
        $verification.verified_runs -ne 380 -or (Test-Path -LiteralPath (Join-Path $output 'manifests/execution.failed.json')) -or
        (Test-Path -LiteralPath (Join-Path $output 'manifests/evaluation.pending.json'))) {
        throw 'The official verification receipts, source or coverage did not pass the launcher completion checks.'
    }
    $summary = Join-Path $output 'summary.csv'
    $headline = @(Import-Csv -LiteralPath $summary | Where-Object {
        $_.scenario_id -eq 'cluster052-db-c05-s25' -and $_.metric -eq 'db_select_attempts_per_1000' -and
        $_.policy -in @('lru_all','lru_twohit')
    })
    if ($headline.Count -ne 2 -or @($headline.policy | Sort-Object -Unique).Count -ne 2 -or
        @($headline | Where-Object { $_.n -ne '5' -or [string]::IsNullOrWhiteSpace($_.median) }).Count) {
        throw 'The expected two measured PostgreSQL headline rows with five samples are missing.'
    }
    Write-Host 'Verified official core. Cluster052, 5% capacity, 25% scan: actual PostgreSQL SELECT attempts per 1,000 requests.'
    $headline | Format-Table policy,n,median,iqr,minimum,maximum -AutoSize | Out-Host
    Write-Host "Complete evidence: $output"
    Write-Host "Verification receipt: $(Join-Path $output 'verification.json')"
    Write-Host "Benchmark stdout: $log"
    $exitCode = 0
} catch {
    Write-Error -Message $_.Exception.Message -ErrorAction Continue
    if ($workspace) { Write-Host "Retained workspace: $workspace" }
    if ($output) { Write-Host "Attempt output, if created: $output" }
    Write-Host 'Keep any existing evidence. Investigate the cause and run a new full attempt after approval; resume is unsupported.'
} finally {
    if ($ownedDb) {
        try {
            Invoke-Checked $docker 'Stop only the attempt-owned PostgreSQL service' @('compose','stop','postgres') | Out-Host
        } catch {
            Write-Warning "Database stop failed for $env:COMPOSE_PROJECT_NAME. Preserve its volume and inspect only that project. $($_.Exception.Message)"
            $exitCode = 1
        }
    }
    if ($atCheckout) { Pop-Location }
    if ($envCaptured) {
        foreach ($entry in Get-ChildItem Env:) {
            if ($entry.Name -match $drop) { [Environment]::SetEnvironmentVariable($entry.Name, $null, 'Process') }
        }
        foreach ($name in $previous.Keys) {
            [Environment]::SetEnvironmentVariable($name, $previous[$name], 'Process')
        }
    }
    if ($locked) { $gate.ReleaseMutex() }
    if ($gate) { $gate.Dispose() }
}
exit $exitCode
