# S5 execution and reproduction runbook (draft for Hậu)

Execution is implemented; scientific aggregation, matched recovery, plots and full evidence verification remain S6. S7 still freezes candidate/environment and authorizes a pilot before official measurement. Current S5 evidence is development only. See S5_REPORT.md for actual commands/results/estimates, not a research performance claim.

## Prepare and inspect the complete plan

Use Python3.12.5, the unchanged requirements.lock and editable package from README. Docker Desktop/Linux containers is required for real DB execution. Do not run other benchmarks during execution. From repository root:

```powershell
.\.venv\Scripts\python.exe -m measure prepare --data-dir data
.\.venv\Scripts\python.exe -m measure prepare --data-dir data --offline
.\.venv\Scripts\python.exe -m measure reproduce --profile core --data-dir data --dry-run
```

Preparation invokes the S2 implementation, not a second generator/parser. It verifies pinned prefixes, normalized/workload checksums, frozen descriptors and idempotent output reuse. `--offline` requires cached sources and never substitutes synthetic data or contacts the network. To prepare a **new** root from an existing verified cache, use `prepare --data-dir NEW --offline --import-cache data`; all four pinned trace/README/license prefixes are imported and reverified. The source cache is not moved/deleted. Acquisition metadata can differ while scientific bytes remain identical.

Dry-run reads the prepared index and frozen config; it never prepares, replays, starts Docker, creates an output directory or emits a completed-run marker. It prints every ordered run, policy, repeat, paired block, workload hash, effective B and request count. Invalid/missing/duplicate conditions fail; no silent profile reduction.

| Profile | Planned execution |
|---|---|
| core | 360 SIM +20 DB, 380 runs, 21.84M requests |
| sim-only | 360 SIM, 21.6M requests; no actual DB claims |
| development | One fixed cluster052/c05/s25 LRU SIM run +one corresponding DB run, repeat1; frozen 60k/12k lengths |
| pilot | Primary c05/s25 SIM three policies +both DB scan conditions/two policies, repeat1;7 runs, separate purpose/output |

Core remains2 traces×3 capacities×4 scan fractions×3 SIM policies×5=360, then primary trace×1 capacity×2 scan fractions×2 DB policies×5=20. LFU is supplementary SIM only. Development/pilot are explicit profiles, never a smaller core disguised as complete.

## Fixture smoke and actual execution

```powershell
.\.venv\Scripts\python.exe -m measure smoke --sim-only --output data/s5-development/my-sim-smoke
.\.venv\Scripts\python.exe -m measure smoke --output data/s5-development/my-http-smoke
.\.venv\Scripts\python.exe -m measure reproduce --profile development --purpose development --offline --output data/s5-development/my-execution
```

Smoke uses frozen original/counterexample inputs and explicit tiny adapters through the same simulation/HTTP replay primitives. It writes fixture_only=true smoke evidence, not fabricated core descriptors or raw research runs. The three-column aabbaabb CSV receives explicit2/2/2/2 phases; shared bytes are unchanged, B2200 is never increased. Real smoke starts actual Compose PostgreSQL and owned single-worker local API processes. Docker/PG failure is nonzero, never a skip or mocked fallback. `--sim-only` explicitly excludes DB verification.

Future official execution syntax, **not executed as part of S5**:

```powershell
python -m measure reproduce --profile core --purpose official --offline --data-dir data --output data/s7-development/official-staging/NEW_EXPERIMENT
```

The official option requires a clean source candidate and complete scientific profile. Output path must be new, even if an existing directory is empty; there is no implicit overwrite/resume. Default purpose is development. For pilot use `--profile pilot --purpose pilot` and a separate output root. Always retain failed roots. Do not run two CLI instances/manual runners concurrently: each plan executes sequentially, and external competing workload makes SQL counters/environment invalid.

`aggregate`, `verify`, `plots` are exposed only to return status3 with an explicit not-implemented-until-S6 message. They do not fabricate PASS or placeholder tables. `manifests/execution.json` means raw execution/integrity completed, with scientific_verification=pending_S6; it is not a final scientific verification result.

## Deterministic paired order

One local Random(20261127), separate from workload RNG, expands a sorted condition index. Execute all SIM blocks, then DB blocks. Within each layer/repeat block shuffle conditions, then randomize the adjacent LRU/two-hit pair; supplementary LFU follows the SIM pair. Every condition/policy occurs five times in core. Group identity includes scenario/repeat; the pair uses the exact same workload hash, B, content, prewarm, HTTP settings and machine session. Index dictionary order/global RNG state/performance outcomes never determine order. Full order and plan SHA are immutable in experiment.json **before the first replay**. Runs never overlap in a single invocation; no performance-based reordering.

## DB run lifecycle and measurement

Public interface remains:

```python
cachepol.driver.run(scenario: dict, workload_path: Path,
                   policy_name: str, repeat: int, output_dir: Path) -> dict
```

Validate the exact DB descriptor/S2 linkage/full CSV before any workload execution. Reuse S3's direct CSV/hash/phase and effective-budget validation with an explicit DB layer; never change effective B. Verify PG health and idempotently verify/seed the **same union of both DB workloads**, all6896 keys, before either policy. Start a new owned service process per run (one Uvicorn worker, inherited bound loopback socket, avoiding port-owner races), reset policy/counters, prewarm by S4's deterministic full table scan, and verify empty application state after prewarm. Existing extra development QA rows are retained equally; official execution later needs a dedicated clean database environment, not automatic deletion of a reused volume.

Replay warmup→pre→scan→post without reset. Exactly one outstanding workload request, persistent HTTP/1.1 connection, max connections/keepalive1, keepalive30s, redirects/retries0, no proxy environment, no artificial delay. HTTP component timeouts: connect3s/read10s/write10s/pool3s. An enclosing asyncio deadline enforces a total10s HTTP request budget, including streaming response receipt, rather than pretending HTTPX's inactivity timeout is a total deadline. Administrative controls use separate untimed deadlines. No hidden item warmup/health requests beyond the frozen workload.

For each item, construct URL/expected payload before starting perf_counter_ns. Start immediately before dispatch, scheduled_ns=start_ns in serial mode. Read full body and check content, then end timing before JSON/disk logging. This follows frozen S0.1 terminal-body/integrity boundaries; the S5 prompt's shorthand “after body” does not remove content processing required by the contract. Request latency=end-start, HTTP roundtrip identical in core. Measured server handler/query headers stay separate; they never replace E2E. No fake request CPU time or simulated DB latency.

Phase start is its first dispatch, end is the final terminal completion; earlier in-window replay/logging overhead is included in phase wall duration, final logging and phase controls excluded. measured_wall_s sums pre+scan+post only. Full wall_s spans warmup through post and includes boundary gaps. Warmup state/counters retained but excluded from measured totals. Successful-content-only nearest-rank phase percentiles are raw per-run metrics, not cross-run aggregation. Throughput uses measured successful requests/measured_wall_s, not offered-load claims.

Each boundary obtains S4's snapshot/deltas/phase peak and actual SQL counters. No per-item full-cache snapshot. Logical bytes and peaks follow S1/S3; API process RSS is sampled opening/closing/every1000 and CPU is user+system phase delta. PG process CPU unavailable is explicitly null/reason. Pre hot-set membership is evaluation only, never supplied to the policy; retain the same explicit denominators as S3. Post200-request windows (DB) and matched no-scan identity are observations only; recovery remains null/pendingS6, no pre-average substitute.

Driver outcomes, service counters and actual PostgreSQL `pg_stat_statements` calls/rows are separately recorded. PG probes occur outside timed phase intervals, identically across policies. Successful HIT must cause zero workload SELECT and MISS one. Completed PG statement evidence cannot prove failed/unreceived SQL; missing/error headers stay null with reasons, not inferred from policy. Any response/content/header/counter/configuration/parity failure invalidates the attempt.

## Evidence, purpose and integrity

Per-experiment root:

```text
manifests/experiment.json             # purpose, environment, full prepublished plan+hash
manifests/run_000.json                # actual execution receipt, summary/storage hashes
manifests/execution.json              # all planned raw executions succeeded; S6 pending
raw/db/SCENARIO/POLICY/run_1.json      # unchanged frozen v2 run record
raw/db/SCENARIO/POLICY/run_1/requests.jsonl.gz
raw/db/SCENARIO/POLICY/run_1/outcomes.jsonl.gz
raw/db/SCENARIO/POLICY/run_1/{snapshots,service_boundaries,sql,lifecycle,database_setup,metrics,windows,storage}.json
```

Frozen root/request/phase/snapshot schemas remain unchanged. Request records include all IDs, phase/key/size/scan flag, actual status/HIT/MISS, separately observed SQL headers, timings and unavailable reasons. Linked outcomes retain expected payload specification/digest, actual digest, integrity/success and sanitized error codes. Complete per-request evidence is preserved, with no downsampling or latency rounding. No raw passwords/DSN/environment dump/hostname/MAC/serial is collected. Machine session ID is a random experiment identifier, not a private hardware identifier.

Root metadata plus experiment/receipt linkage record actual commit, dirty state, source hashes, lock/dependency/Python versions, OS/CPU/RAM, scenario/effective config, workload/source/base hashes, PG version, purpose fixture/development/pilot/official, planned/actual order and UTC start/end. Dirty precommit S5 development runs honestly identify S4 HEAD plus current source hashes; they do not pretend to run the future commit. Source/dependency identity must match the prepublished context. Any worktree dirtiness caused by new measurement outputs is recorded separately from the candidate-clean state at experiment creation; scientific source hashes stay fixed.

## Lossless storage extension v1 (scientific schema stays v2)

V2 already permits referenced compressed logs. S5 adds an **operational storage_version=1 sidecar**, not fields inside closed request/run/snapshot records. JSON is sorted compact UTF-8/LF/noNaN; gzip JSONL level1/mtime0/empty filename. `storage.json` inventories every bundle data artifact with SHA256 of stored bytes, SHA256 of full logical decompressed bytes, stored/logical lengths and JSONL record count. The reader streams to EOF, validates complete JSONL lines and gzip CRC/trailer; corrupted/truncated/missing/unlisted files fail. A completed root summary and receipt are published only after round-trip audit. Root summary SHA/storage-sidecar SHA live in the external immutable run receipt to avoid self-hash recursion.

S3 gzip/record semantics stay compatible; the old S3 integrity.json is preserved. S5 experiments add storage.json before completion; direct legacy S3 use retains its prior cleanup/API semantics. Older v2 consumers can stream the same request records and ignore the optional sidecar, while S5/S6 consumers additionally require/validate storage envelope1 for S5 runs. There is no silent rewrite/migration of historical completed evidence; inspect old files using `cachepol.evidence.inventory` or create a separately checksummed audit envelope. Never patch scientific records to reduce size.

Raw files remain compressed throughout creation/verification; no simultaneous full uncompressed copy is required. Already-gzipped data gains little from another ZIP compression pass; use ZIP64-capable tooling, preserve file bytes/paths/checksums, and allow space for archive plus working tree/.git. Actual S3/S5 round-trip/compression/ZIP tests and revised full matrix estimates are in S5_REPORT.md. Importantly, S3's2.47GB estimate already describes stored gzip, not uncompressed JSONL.

GitHub regular Git blocks files over100MiB and recommends small repositories; current [official large-file guidance](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) and [release limits](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) were consulted2026-11-28. A multi-GB complete evidence set should not be pushed as one Git blob. Before S7 agree on full rubric-compliant `results/` delivery (including source .git in final package), and optionally checksummed release parts/shared storage. This is a distribution proposal, not permission to omit records or an assertion that an upload occurred. No automatic upload, LFS migration, dataset deletion or scenario/repeat reduction is implemented.

## Failures, interrupts and restart

Input errors reject before replay. Per-run exclusive reservation prevents duplicate publication; an existing completed, failed, partial-locked run cannot be overwritten. An owned temporary bundle becomes authoritative only when the frozen root run summary is atomically published last. An ordinary DB/request failure preserves compressed logs, terminal failed request/outcome and progress. Ctrl+C records the interrupted issued request when cancellation is observable, then exits130. No next dispatch or retry occurs after terminal failure. Missing/unknown outcomes are not fabricated. Failed partials have explicit version1 attempt markers, never fabricated four-phase “ok” summaries. No completed-run marker is created for failure.

Experiment failure writes execution.failed.json with planned/executed counts and error type; earlier completed raw runs/receipts remain intact and the matrix is not marked complete. S5 SIM orchestration similarly preserves partials; direct legacy S3 cleanup remains as documented. Hard process/host death can leave a partial gzip/lock without a final trailer; integrity checking rejects it. Preserve and inspect; do not silently repair it or treat it as a completed measurement.

There is **no automatic resume**. Choose a new experiment root after a failure/source/config/machine change and retain previous attempts. Do not merge roots, select the fastest successful attempt, or silently exclude failed paired blocks. S7/Hậu determine the candidate/run selection protocol. Owned API processes are drained/stopped after each run; PostgreSQL volume and existing content are never dropped. Use `docker compose stop postgres` after all work; unrelated resources untouched.

## Hậu's later handoff checklist

After S6/S7 approval: clone exact candidate SHA, install lock, verify versions and free disk, prepare/verify pinned data (or import verified cache), run unit/full integration tests and both smoke modes, inspect core dry-run380/order/hashes, run separately labeled pilot, then freeze host/config/source and run the authorized full core once with five repeats. Retain complete `results/`, failed attempts, receipts/checksums and measured environment; invoke S6 aggregate/verify only after they are actually implemented. Compare a sample of raw outcomes/counters yourself. This draft does not claim independent QA, fresh-clone handoff acceptance or official measurements.


## S7 pilot and release runbook

Use `python -m measure reproduce --profile pilot-paired --purpose pilot --offline --output data/s7-development/PILOT_ID` for the required eight runs (four SIM/four DB with both zero-scan controls and both primary policies). Legacy `pilot` still selects seven runs. README, CORE_HANDOFF and QA_RUNBOOK give current fresh-clone ordering, dedicated COMPOSE_PROJECT_NAME/port/volume, evaluation commands and no-resume workflow. Complete one-command execution now performs S6 aggregation/figures/verification and writes evaluation.json; old pending_S6 fields in historical raw receipts do not certify evaluation. Official core is code/dry-run audited at S7, not executed. Hậu must independently run the application/QA before official measurement. Scientific matrix/config/schema and S1–S6 producer algorithms remain unchanged.
