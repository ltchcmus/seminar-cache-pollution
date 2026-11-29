# Complete official reproduction

**IMPLEMENTED — FULL EXECUTION NOT YET VERIFIED.** Official measurement remains `HOLD_PENDING_PUBLICATION_CONFIRMATION`. Hậu uses this launcher for independent reproduction. Thịnh uses the [original tagged CLI](qa/THINH_OFFICIAL_BENCHMARK_HANDOFF.md) for the canonical benchmark and F4. See the [team delivery plan](qa/CROSS_MACHINE_COMPARISON_PLAN.md).

## Prerequisites and exact command

Use Windows, PowerShell **7.4 or later** (`pwsh`), Git for Windows, **CPython 3.12.5**, and Docker Desktop with a local named-pipe context, Linux containers and Compose. Allow network access to acquire the pinned source inputs, packages and pinned PostgreSQL image. Use one idle, powered host and close the dashboard and any competing experiment jobs. Allow **20 GB minimum**, preferably **30 GB**. The publication limits and final arrangement must be confirmed separately.

From a fresh public checkout of `main` after PR #3 lands:

```powershell
.\reproduce.ps1 -ConfirmOfficial
```

The script resolves the repository from its own path, so it can also be invoked by absolute path from a different directory. `-ConfirmOfficial` is an explicit statement that the required human decisions have been made. It does not change project approval records. If `py -3.12` selects another patch version, pass `-PythonExe 'C:/path/to/python.exe'` for the exact CPython installation. Optional `-CachePath 'C:/path/to/prepared-data'` imports the four verified files from that directory's `raw/` folder. The default acquires pinned inputs independently from the public sources. The cache argument is resolved relative to the caller's directory and read in place. There is no POSIX launcher or Linux/macOS full run verification here.

## Frozen source and execution

1. Check Python, local Docker and Compose, disk and competing research/dashboard processes. A session mutex prevents a second invocation of the Windows launcher in the same Windows session.
2. Resolve `seminar-v1.0.0`. If missing locally, fetch that tag from origin. Verify annotated object `f209b67fbdb978a54d171c091aad71b27a0ff38a` and exact peeled commit `229d327f4a4653891805eb81c3e95fc902a2afc4`. The caller's branch and file changes stay in their original checkout.
3. Create a new detached worktree and fresh venv per attempt. Verify the dependency lock, the scientific configuration, 47 installed pins and `pip check`. Check the source fingerprint `9244d9de217d84295fb11c3715b794275321dde51285ee23d95dc4103270a483` and worktree cleanliness.
4. Prepare isolated inputs, audit both mapped Twitter trace prefixes and pinned source documents, verify all workloads and descriptors, and check the canonical core plan against [F2](qa/evidence/f2/core-plan.json).
5. Start a uniquely named PostgreSQL project with an unused loopback port and a fresh volume. Verify schema, health and PostgreSQL 16.15. The frozen driver seeds, validates payloads and prewarms the DB during replay according to the protocol. The launcher does not duplicate those steps.
6. Run the frozen CLI once with `reproduce --profile core --purpose official --offline --data-dir <attempt-inputs> --output <new-evidence-root>`. The CLI reuses the prepared offline inputs, records ordered runs and full raw evidence, then performs the existing official evaluation, plots and verification.

The complete matrix has **360 simulator runs** (two traces, three capacities, four scan fractions, three policies, five repeats) and **20 DB runs** (cluster052, 5% capacity, 0%/25% scan, LRU/Two-hit, five repeats), for **21,840,000 request decisions**. Model and live PostgreSQL measurements retain separate meanings. [Official protocol](EXPERIMENT_PROTOCOL.md)

## Paths and terminal output

Paths below are relative to the checkout containing the launcher. The attempt ID is UTC time plus a random identifier.

| Location | Contents |
| --- | --- |
| `data/s7-development/reproduction-workspaces/<attempt-id>/source/` | Exact detached Git worktree. Contains ignored local DB credentials. |
| `data/s7-development/reproduction-workspaces/<attempt-id>/venv/`, `inputs/` | Attempt-local venv and prepared data. |
| `data/s7-development/reproduction-workspaces/<attempt-id>/input-audit.json`, `execution.log` | Input audit and replay stdout. Native errors remain visible on stderr. |
| `data/s7-development/official-staging/<attempt-id>/` | Self-contained result bundle outside the measurement worktree. The CLI creates the previously absent attempt directory. |

The launcher prints paths and project identity before execution, streams the original per-run JSON progress, then prints a table of policy, sample count, median, IQR, minimum and maximum. Its representative metric is actual DB SELECT attempts per 1,000 requests for cluster052, 5% capacity and 25% scan, read from the verified `summary.csv`. Conclusions depend on measured values.

The result bundle preserves `manifests/experiment.json`, 380 `manifests/run_*.json` receipts, `manifests/execution.json`, and `raw/<layer>/<scenario>/<policy>/run_<repeat>.json` with its adjacent compressed request, phase and storage evidence. Output includes hit/miss, modeled reads and actual SELECTs, HTTP latency/throughput, budget and retention metrics, recovery and censoring, and repeat/paired statistics under `evaluation/`. Claims, PNG and SVG figures, `figures/plot_data.json`, `verification.json`, and `manifests/evaluation.json` trace these results to the evidence and checksums.

## Verification and failure behavior

The frozen CLI's core evaluation independently inspects raw records, builds tables and figures and validates their complete artifact inventory. The launcher checks its actual exit, all 380 run receipt files, source and plan identity, the completed evaluation receipt and the recorded `verified_official_core` status. It does not run an additional expensive full-data pass. For an independent re-audit, run the following from the attempt's frozen worktree with its attempt-local Python, using the absolute evidence path:

```powershell
& $attemptPython -m measure verify --results $evidenceRoot --profile core --scope official
```

Use `--scope raw` for request/run evidence or `--scope completed` for completed evaluation. In the core profile the completed audit uses the official publication gate. These are read-only audits. [Verification lifecycle](EVALUATION.md)

The launcher returns nonzero on a failed prerequisite, freeze check, setup operation, replay or receipt gate. Ctrl+C interrupts the attempt. Preserve partial evidence, any failed/pending receipt, the worktree and the logs. Diagnose the exact failure before starting a full new attempt. The CLI does not resume, overwrite or combine attempts. The launcher stops only its owned PostgreSQL service in its cleanup path and retains the volume. If the host or shell stops abruptly, check the recorded Compose project and stop only that project once capture is safely finished.

## Publication and cost

Before publication, copy the complete successful evidence root to a **new** `results/` directory or the instructor-approved location. Keep the relative paths and original measurement SHA. Compare copy and source file inventories by relative path, byte count and SHA256, check all 380 run receipts and logical record counts, and run the official verifier against the copy before accepting it. Keep the input-audit receipt and execution log with the handoff. Exclude passwords, `.env`, venvs, and Docker volumes from the submission. The launcher does no publication, uploads or Git pushes.

F2 projections are approximately **70 min** of raw replay, **25 min** for one raw verification pass, **2.56 GB** of stored raw and **5.72 GB** for a ZIP64 submission including Git. Setup, complete evaluation, copies, extra verification, packaging and local host conditions affect time and space. Preserve complete evidence, including every request and all five repeats. [Publication feasibility](qa/PUBLICATION_FEASIBILITY.md)
