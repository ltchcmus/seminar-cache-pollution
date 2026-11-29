# Cross-machine comparison and delivery

**Execution authorization: HOLD_PENDING_PUBLICATION_CONFIRMATION.** Cong owns engineering integration and accepts the handoff. [Hậu](HAU_REPRODUCTION_HANDOFF.md) produces an independent full reproduction on his host. [Thịnh](THINH_OFFICIAL_BENCHMARK_HANDOFF.md) produces the predesignated canonical official run on his host and performs F4. Both use `seminar-v1.0.0` at `229d327f4a4653891805eb81c3e95fc902a2afc4`. Each bundle must verify **380 runs, five repeats per condition and 21,840,000 decisions** on its own.

| Check | Compare between bundles | Interpretation |
| --- | --- | --- |
| Scope and identity | Source SHA and fingerprint, lock, workload hashes, policy/budget, plan order and config | Exact matches required. Keep machine and session IDs distinct. |
| Deterministic outcomes | Request order, HIT/MISS, SIM reads, DB SELECT counts, logical peaks, hot-set retention and recovery | Require exact equality for equivalent recorded inputs and conditions. Investigate discrepancies and keep both originals. |
| Timing and measured host effects | DB HTTP p50/p95/p99, throughput, machine/OS/Docker, power and observed load | Compare per-host medians and spread separately within identical conditions. Describe variation and host limitations. |
| Paired policy effect | Each machine's own five matched repeats, zero-scan controls and censoring | Compare direction and magnitude across hosts. Use Thịnh's verified metrics for canonical conclusions. |

Join by layer, trace, capacity, scan fraction, policy and repeat, then use the work's published paired effects to compare each host in scope. Preserve per-run source paths and report effects in their actual units. Keep SIM modeled reads separate from actual DB SELECTs. Do not pool the runs into ten repeats, splice bundles, select the faster host after observing results, or substitute Hậu's bundle for a failed canonical attempt. Missing or failed evidence is a blocker to the corresponding claim.

## Delivery commands

Run **after** the successful measurement and official verification. The individual handoff sets `$repo`, `$attempt`, `$evidenceRoot`, `$sourceCheckout`, `$auditPython`, `$publicationBranch`, `$publicationLane` and `$proofFiles`. Use PowerShell 7.4+. These commands use a new worktree and branch from remote main for publication. If your publication branch already exists, stop and coordinate with Công before continuing on it. Do not rerun measurement from a publication branch.

The owner's `data.zip` ignore rule applies to that basename at any depth. The explicit exception under `results/` keeps a published archive with that name visible. Ignored staging is local storage, so copy complete bundles to the delivery location before treating them as published. The pre-existing `*.log` rule still applies. The commands below copy the separate console log as `execution.txt` without changing its payload or any path inside the result bundle.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
git -C $repo fetch origin
$publication = Join-Path (Split-Path -Parent $repo) ("publish-" + ($publicationBranch -replace '/','-'))
git -C $repo worktree add -b $publicationBranch $publication origin/main
$relative = "results/$publicationLane/$attempt"
$copy = Join-Path $publication $relative
$handoffRelative = "results/handoff/$publicationLane/$attempt"
$handoff = Join-Path $publication $handoffRelative
if ((Test-Path -LiteralPath $copy) -or (Test-Path -LiteralPath $handoff)) { throw 'Publication paths must be new.' }
New-Item -ItemType Directory -Path (Split-Path -Parent $copy), $handoff | Out-Null
Copy-Item -LiteralPath $evidenceRoot -Destination $copy -Recurse
function Get-EvidenceInventory($root) {
    Get-ChildItem -LiteralPath $root -Recurse -File -Force | ForEach-Object {
        $path = [IO.Path]::GetRelativePath($root,$_.FullName).Replace('\','/')
        if ($path -match '(^|/)(\.env(\..*)?|\.venv|venv)(/|$)|\.(pem|key)$') { throw "Do not publish $path" }
        [pscustomobject]@{path=$path; bytes=$_.Length; sha256=(Get-FileHash -LiteralPath $_.FullName).Hash}
    } | Sort-Object path
}
$original = @(Get-EvidenceInventory $evidenceRoot)
$copied = @(Get-EvidenceInventory $copy)
$delta = Compare-Object $original $copied -Property path,bytes,sha256
if ($delta -or $original.Count -ne $copied.Count) { throw 'Bundle copy differs.' }
$original | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $handoff 'inventory.json') -Encoding utf8
foreach ($file in $proofFiles) {
    if (Test-Path -LiteralPath $file -PathType Leaf) {
        $name = [IO.Path]::GetFileName($file)
        if ($name.EndsWith('.log')) { $name = [IO.Path]::ChangeExtension($name,'txt') }
        Copy-Item -LiteralPath $file -Destination (Join-Path $handoff $name)
    }
}
Push-Location -LiteralPath $sourceCheckout
try {
    if ((git rev-parse HEAD) -ne '229d327f4a4653891805eb81c3e95fc902a2afc4' -or (git status --porcelain)) { throw 'Use clean frozen verifier.' }
    & $auditPython -m measure verify --results $copy --profile core --scope official |
        Tee-Object -FilePath (Join-Path $handoff 'official-verification.json')
} finally { Pop-Location }
notepad (Join-Path $handoff 'HANDOFF.md')
```

In `HANDOFF.md` include the owner, role, source SHA, plan digest, machine identity/specs, evidence path and count, verifier result, failures or differences, and recipient. Thịnh includes or links the F4 report with per-claim raw references. If storing attachment links instead of payloads is approved, deliver the complete lossless bundle and inventory through that arrangement. Verify extracted checksums, record counts and official scope there. Never drop records to meet a limit.

For normal Git publication, check GitHub's [file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) and [push limit](https://docs.github.com/en/get-started/using-git/troubleshooting-the-2-gb-push-limit). The commands below use conservative limits of 50 MiB per file and 512 MiB per batch. They stage one scenario's complete run groups at a time, then the manifest, evaluation files and handoff. If an actual artifact or batch is larger, stop and arrange a compliant lossless delivery without cutting the matrix. Treat the branch as incomplete until the final commit and post-copy verification.

```powershell
function Push-EvidenceBatch([string[]]$paths) {
    $payload = @($paths | ForEach-Object { Get-ChildItem -LiteralPath $_ -Recurse -File -Force })
    if (($payload | Where-Object Length -GT 50MB) -or (($payload | Measure-Object Length -Sum).Sum -ge 512MB)) {
        throw 'Batch exceeds the conservative Git publication limit; preserve it and coordinate an approved delivery.'
    }
    git add -- @paths
    git diff --cached --check
    if (@(git diff --cached --name-only).Count -ne $payload.Count) { throw 'A batch file is ignored, missing or already tracked. Inspect the index before pushing.' }
    git commit -m "research: preserve $attempt evidence batch"
    git push -u origin "HEAD:refs/heads/$publicationBranch"
}
Push-Location -LiteralPath $publication
try {
    foreach ($layer in Get-ChildItem -LiteralPath (Join-Path $relative 'raw') -Directory) {
        foreach ($scenario in Get-ChildItem -LiteralPath $layer.FullName -Directory) {
            $scenarioPath = [IO.Path]::GetRelativePath($publication,$scenario.FullName)
            Push-EvidenceBatch @($scenarioPath)
        }
    }
    $derived = @(Get-ChildItem -LiteralPath $relative -Force |
        Where-Object Name -NE 'raw' |
        ForEach-Object { [IO.Path]::GetRelativePath($publication,$_.FullName) })
    Push-EvidenceBatch ($derived + @($handoffRelative))
    $tracked = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    git -c core.quotePath=false ls-files -- $relative | ForEach-Object { $null = $tracked.Add($_) }
    $missing = @($original | Where-Object { -not $tracked.Contains("$relative/$($_.path)") })
    if ($missing.Count -or (git status --porcelain)) { throw 'Publication is incomplete.' }
    git rev-parse HEAD
    git ls-remote origin "refs/heads/$publicationBranch"
} finally { Pop-Location }
```

Give Công the remote SHA, full bundle path and handoff inventory. Validate a fresh public checkout or approved download before final acceptance. Keep the frozen measurement identity recorded in every artifact. No evidence publication or benchmark is executed as part of F2.4.
