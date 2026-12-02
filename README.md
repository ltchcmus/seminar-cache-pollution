# Cache Pollution: Does Waiting for a Second Access Reduce Database Reads?

CSC13114 · Advanced Web Application Development

At a fixed cache size, how does two-hit admission change database reads and post-scan recovery compared with admit-all LRU? We counted actual PostgreSQL SELECTs separately from modeled reads and measured client HTTP latency and logical memory.

A one-time scan can admit keys that are never reused and evict keys that would otherwise hit. Two-hit tracks first touches in a bounded ghost table and evaluates admission on a subsequent request. Its 10% ghost reserve is charged against the same total logical byte budget. Either policy can perform better depending on the workload.

At 25% scan on cluster052, Two-hit made 233 extra SELECTs in 10,000 measured requests. LRU recovered after 800 requests and Two-hit after 1,200. On cluster017, Two-hit reduced modeled reads across all 12 simulation settings.

**Submission materials.** The official benchmark completed 380 runs at frozen tag `seminar-v1.0.0` (229d327f4a4653891805eb81c3e95fc902a2afc4). [Report](REPORT.md) · [16-slide PDF](slides.pdf) · [Editable slides and presenter notes](presentations/detailed/slides.pptx) · [Recording and timestamps](TALK.md) · [Independent data on Drive](https://drive.google.com/drive/folders/13dNrWpnBQTWEtm7_fdnPy5PfeNmELDg3) · [Results and raw evidence](results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/OFFICIAL_RESULTS_INDEX.md) · [Self-assessment](SELF_ASSESSMENT_REPORT.md).

## Architecture

Pinned trace prefixes → verified workload descriptors → shared LRU, Two-hit and LFU policies → simulator or FastAPI HTTP service backed by PostgreSQL → request records and run receipts → verification, tables, figures and claims. Cache Pollution Lab is an optional local interface to these tools. [Policies](docs/POLICIES.md) · [Workloads](docs/WORKLOAD.md) · [Simulator](docs/SIMULATOR.md) · [Service](docs/SERVICE.md)

## 1. Try Cache Pollution Lab

Use Git for Windows and **CPython 3.12.5**. Docker Desktop with Linux containers and Compose is required for the HTTP/PostgreSQL lab, real smoke and DB pilots. The cache playground and browsing a prepared bundle require no database.

```powershell
git clone --branch main https://github.com/ltchcmus/seminar-cache-pollution.git
cd seminar-cache-pollution
py -3.12 --version
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip --isolated install -r requirements.lock
.venv/Scripts/python.exe -m pip --isolated install -e . --no-deps --no-build-isolation
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m dashboard.server
```

Verify the version is exactly **3.12.5** before creating the venv. Open [http://127.0.0.1:8765](http://127.0.0.1:8765). If the port is occupied, launch with `--port 8766` and open that port. The dashboard checkout contains the interface. Benchmark jobs use a detached copy of the frozen source.

| Screen | What to do |
| --- | --- |
| Research overview | Check environment, release identity and available bundles. |
| Cache playground | Replay the original fixture and the `aabbaabb` counterexample, or enter exploratory keys and a byte budget. |
| HTTP & PostgreSQL lab | Start the isolated demo, seed fixture keys, change policy, send requests, inspect SQL counters and stop the owned service. |
| Dataset & workloads | Prepare online or import an offline cache, verify inputs and compare scan workloads with their matched controls. |
| Experiment runner | Run smoke, a two-run development experiment or the eight-run QA pilot. Inspect the official dry-run, job exits and logs. |
| Results explorer | Select one bundle, inspect source and purpose, and filter or download tables. |
| Research charts | Compare policies and conditions using published tables and browse the original figures. |
| Recovery & statistics | Compare post-scan windows with the matched control and inspect censoring and paired effects. |
| Evidence verification | Run the real raw, completed or official verification scope and inspect its exit status. |
| Evidence & export | Page through raw records, trace claims to artifacts and export unchanged files. |
| Seminar guide | Follow the guided demo and switch to large type for projection. |

[Dashboard guide](dashboard/README.md) · [Vietnamese demo guide](dashboard/DEMO_GUIDE_VI.md) · [Feature coverage](dashboard/FEATURE_COVERAGE.md) · [Rendered screenshots](dashboard/screenshots/README.md) · [Chart regeneration and export](docs/qa/F2_5_VISUALIZATION_AUDIT.md)

## 2. View existing results

### Dataset and Pre-generated Research Artifacts

The download link is available. **Archive SHA256 pending.** Verify the published checksum before extracting. The archive is optional for independent reproduction.

- Google Drive: [Download cache-pollution-data.zip](https://drive.google.com/file/d/1wZlIz1C5PBBSVq1Iks_Z57aAWDgb5cIZ/view?usp=sharing)
- Archive name: `cache-pollution-data.zip`
- Archive SHA256: `TODO_ARCHIVE_SHA256`

| Directory the archive may include | Role |
| --- | --- |
| `data/raw/` | The two checked trace prefixes and pinned source documents. Inputs for offline preparation. |
| `data/normalized/`, `data/workloads/` | Reproducible normalized slices and workload CSVs. Preparation can regenerate them. |
| `data/repro/` | Optional copies from reproducibility checks. |
| `data/s3-development/`, `data/s4-development/` | Historical simulator and HTTP/DB fixture and development evidence. |
| `data/s5-development/`, `data/s6-development/` | Historical runner, parity, evaluation and storage QA, including diagnostic attempts. |
| `data/s7-development/` | QA and pilot evidence. The validated F1.5 pilot lives at `data/s7-development/f15/final-pilot/` when included. |
| `data/downloads/` | Optional acquisition scratch space. The current prepared tree does not require it. |

For redistribution, exclude all `.env` files, passwords, private keys, tokens, virtual environments and Docker volumes, including those nested in local worktrees or QA folders. Keep all intended research evidence and its checksums.

**Install a published archive into a fresh dashboard clone.** Download using the link above and wait for its published SHA256 before extraction. Verify the hash, then extract to an empty staging folder. The archive must contain one top-level `data/` folder, with `data/manifest.json` and `data/scenarios.json` inside it. Inspect staged contents for unexpected files or secrets before copying.

```powershell
$archive = 'C:/path/to/cache-pollution-data.zip'
$expected = 'TODO_ARCHIVE_SHA256' # Replace with the published 64-digit SHA256.
if ($expected -notmatch '^[a-fA-F0-9]{64}$' -or
    (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected) {
    throw 'Missing or mismatched published SHA256.'
}
$stage = Join-Path $env:TEMP ('cache-pollution-' + [Guid]::NewGuid().ToString('N'))
.venv/Scripts/python.exe -m zipfile -e $archive $stage
if ($LASTEXITCODE -ne 0) { throw 'Archive extraction failed.' }
```

After inspection, run this from the repository root. It checks every top-level collision before copying and refuses to merge existing directories. The tracked data index files may already exist and must match byte for byte. If a collision is reported, keep the existing files and choose a fresh clone for the archive.

```powershell
$source = Join-Path $stage 'data'
$target = (Resolve-Path -LiteralPath './data').Path
if (!(Test-Path -LiteralPath (Join-Path $source 'manifest.json') -PathType Leaf) -or
    !(Test-Path -LiteralPath (Join-Path $source 'scenarios.json') -PathType Leaf) -or
    (Test-Path -LiteralPath (Join-Path $source 'data'))) {
    throw 'Expected one top-level data/ directory with published manifests.'
}
$items = Get-ChildItem -LiteralPath $source -Force
foreach ($entry in $items) {
    $dest = Join-Path $target $entry.Name
    if (!(Test-Path -LiteralPath $dest)) { continue }
    if ($entry.PSIsContainer -or !(Test-Path -LiteralPath $dest -PathType Leaf) -or
        (Get-FileHash -LiteralPath $entry.FullName).Hash -ne (Get-FileHash -LiteralPath $dest).Hash) {
        throw "Archive would overlap existing evidence: $dest"
    }
}
foreach ($entry in $items) {
    $dest = Join-Path $target $entry.Name
    if (!(Test-Path -LiteralPath $dest)) { Copy-Item -LiteralPath $entry.FullName -Destination $dest -Recurse -ErrorAction Stop }
}
.venv/Scripts/python.exe scripts/verify_prepared_data.py --data-dir data --output data/s7-development/prepared-audit.json
```

Check that `data/` is alongside `README.md`, `scripts/` and `dashboard/`. If the archive contains the F1.5 pilot, select **Results explorer → Rescan available bundles → final-pilot**. Open charts, inspect raw evidence and use **Completed evaluation** verification under the development profile. Historical and pilot results retain their scope labels. No official results are available yet.

### Acquire the inputs independently

Run one preparation command, then audit the result. The audit writes to a separate ignored path. The offline command requires already prepared raw inputs, and cache import requires a directory with `raw/` containing both prefixes and the pinned README and LICENSE.

```powershell
.venv/Scripts/python.exe -m measure prepare --data-dir data
# Offline with the existing cache:
.venv/Scripts/python.exe -m measure prepare --data-dir data --offline
# Or import from another verified cache:
.venv/Scripts/python.exe -m measure prepare --data-dir data --offline --import-cache 'C:/path/to/prepared-data'
.venv/Scripts/python.exe scripts/verify_prepared_data.py --data-dir data --output data/s7-development/prepared-audit.json
```

Both prefixes come from [Twitter cache-trace at commit `1c503676d6972d4394a360e09162149a6c00f516`](https://github.com/twitter/cache-trace/tree/1c503676d6972d4394a360e09162149a6c00f516), each 8,388,608 bytes. SHA256:

| Cluster | SHA256 |
| --- | --- |
| 052 | `52428dc51aa1666949266b81dc2cab9504c3eeb68475b7e661ca735fa3a35392` |
| 017 | `5f7ee16e16c74330c243accd3a5d249b48376f1b0b767cd54c904a86c279d495` |

[Attribution, license and normalization](docs/DATASET.md) · [Budget and scan generation](docs/WORKLOAD.md)

### Local PostgreSQL outside the dashboard

For manual CLI QA use a fresh Compose project and an unused port in the same shell as Python. The dashboard and launcher configure their own projects.

```powershell
$env:COMPOSE_PROJECT_NAME = 'cachepol-my-qa-01'
$env:CACHEPOL_DB_PORT = '55437'
if (!(Test-Path -LiteralPath .env)) { .venv/Scripts/python.exe scripts/local_db.py init-env }
docker compose config --quiet
docker compose up -d --wait postgres
.venv/Scripts/python.exe scripts/local_db.py init
.venv/Scripts/python.exe scripts/local_db.py health
```

Use `docker compose stop postgres` in the same project environment after QA. An authentication failure on an existing volume needs that project's password or a new project and port. A port collision requires a different unused port. Preserve volumes and raw outputs. [DB setup](docs/DB_SETUP.md) · [Troubleshooting and QA](docs/QA_RUNBOOK.md)

## 3. Reproduce the complete official study

To reproduce the study on Windows with PowerShell **7.4+** and the prerequisites above, run from the dashboard/documentation checkout:

```powershell
.\reproduce.ps1 -ConfirmOfficial
```

Hậu uses this launcher for the [independent reproduction](docs/qa/HAU_REPRODUCTION_HANDOFF.md) from a fresh clone. Thịnh uses the [original tagged CLI](docs/qa/THINH_OFFICIAL_BENCHMARK_HANDOFF.md) on his own machine for the canonical benchmark and F4 analysis. Công leads final engineering, release management and result acceptance. Keep the two bundles and statistical samples separate. [Comparison and delivery plan](docs/qa/CROSS_MACHINE_COMPARISON_PLAN.md)

Close the dashboard and stop its jobs before starting. The launcher provisions an attempt-local venv, frozen worktree and PostgreSQL project, prepares and audits inputs, then calls the verified research CLI for the full run, evaluation and official verification. It prints representative measured PostgreSQL SELECT attempts with medians and spread from the verified summary. [Complete reproduction guide](docs/REPRODUCE.md)

| Layer | Conditions | Runs | Decisions |
| --- | --- | ---: | ---: |
| SIM | 2 traces × 3 capacities × 4 scan fractions × 3 policies × 5 repeats | 360 | 21,600,000 |
| DB | Cluster052, 5% capacity, 0% and 25% scan, LRU and Two-hit, 5 repeats | 20 | 240,000 |
| Total | Frozen core matrix | **380** | **21,840,000** |

F2 planning estimates from the F1.5 pilot are **70 minutes** raw execution, **25 minutes** for one raw verification pass, **2.56 GB** stored raw and **5.72 GB** for a ZIP64 submission with Git history. These exclude some setup, evaluation and publication overhead. Actual time and size depend on the host. Reserve at least **20 GB** free (prefer **30 GB**). [F2 budgets and publication requirements](docs/qa/PUBLICATION_FEASIBILITY.md)

### Evidence, verification and interpretation

The output root `data/s7-development/official-staging/<attempt-id>/` holds the original raw records, 380 run manifests, execution/evaluation receipts, tables, claims, figures and storage digests. Keep every request and repeat including unfavorable, neutral and favorable results. The official gate requires official purpose, full coverage and valid completed evaluation. To re-audit a completed bundle use the appropriate explicit scope, as documented in [Evaluation](docs/EVALUATION.md) and [Reproduce](docs/REPRODUCE.md). A failed attempt stays intact, and a new full attempt uses a new root.

SIM reads are modeled. PostgreSQL SELECTs are observed in the live DB replay. HTTP percentiles are computed within runs before repeat summaries. Recovery uses corresponding windows against the matched zero-scan control, with a 95% threshold across three consecutive windows and a separate censored outcome. Logical bytes measure the protocol budget. Timing and throughput describe this host and serial workload, and the two trace prefixes limit generalization. See [Scientific limitations](docs/qa/SCIENTIFIC_LIMITATIONS.md).

## Validation, credits and further reading

F1.5 passed **874 research tests**. F2.2 collected the same 874 tests and checked frozen-source equivalence. Its separate dashboard suite passed **14 tests**, with a real browser walkthrough and PostgreSQL/HTTP checks. The F1.5 and F2.2 pilot bundles are development evidence with one repeat per condition. [F1.5](docs/qa/F1_5_FINAL_VALIDATION_REPORT.md) · [Dashboard tests](dashboard/TEST_REPORT.md) · [Release manifest](docs/qa/RELEASE_MANIFEST.json)

[Contributions](CONTRIBUTIONS.md) · [Frozen contract](docs/CONTRACT.md) · [Experimental protocol](docs/EXPERIMENT_PROTOCOL.md) · [Benchmark internals](docs/BENCHMARK.md) · [Official runbook](docs/qa/OFFICIAL_BENCHMARK_RUNBOOK.md) · [F4 analysis](docs/qa/F4_ANALYSIS_PLAN.md)
