# S3 — deterministic trace simulation engine

Date: 2026-11-28, Asia/Saigon. Công's development implementation and verification. All real-data replay evidence below is **DEVELOPMENT ONLY**; zero official benchmark runs or independent human acceptance claimed.

## 1. Starting and final SHA

Starting `acc9f52e2997454698ba7a4bcafc98ac4114dc2c` on `feat/research-core`, matching remote after fetch, with clean starting tree. Local/remote main was `70fa2f0452de932a786d9eeeb71fe71dceb4acbf`. Baseline: 329 passed in 34.53s, exit 0.

Final SHA is the commit introducing this report: `git log -1 --format=%H -- docs/S3_REPORT.md`. A commit cannot contain its own SHA. Literal final local/remote SHA and post-push status are supplied in the final handoff. Repository: https://github.com/ltchcmus/seminar-cache-pollution.

## 2. Implementation

Implemented sequential, deterministic direct CSV replay using the existing policy factory and S2 descriptors. Validates all inputs before replay/output, models exactly one backend read per miss and completes it once, retains phase state, and publishes immutable raw evidence. No cache logic, trace parsing or workload generation duplicated. Minimal private S1 scalar/mutation instrumentation fills the phase-peak observation gap without changing public behavior. The identical S2 payload routine is extracted to a shared pure module, preserving its old export; simulator never imports workload/trace.

## 3. Files changed

Added `src/cachepol/{simulator.py,payloads.py}`, `tests/{test_simulator.py,test_simulator_integration.py,simulator_support.py}`, `scripts/run_simulation_smoke.py`, `docs/SIMULATOR.md`, this report and compact `docs/s3/` command/JUnit/failure/audit/fixture evidence and two stage-only capture/review helpers. Updated `.gitignore`, `AI-LOG.md`, `src/cachepol/{policies.py,contracts.py,workload.py}`. No new dependency pins. Frozen contract/config/schema, old tests/shared fixtures, trace parser/storage and versioned S2 datasets/metadata are unchanged.

## 4. Public interface

```python
cachepol.simulator.run(scenario: dict, workload_path: Path,
                      policy_name: str, repeat: int, output_dir: Path) -> dict
```

Returns the frozen v2 run summary. Rejects incompatible schema/SIM conditions, unsafe identifiers/paths, disabled/unknown policy, invalid seed/repeat/B/reserve/config, checksum/count/phase/namespace/source/payload/replacement errors, duplicate run IDs and non-directory output roots. No input repair or budget adjustment. S2 companions, when present, must match descriptor, payload/hash and control settings; absent companions are explicitly labeled integrity-only development provenance.

## 5. Replay lifecycle

Validate descriptor and the entire CSV, record real source HEAD/dirty state/file hashes, reserve run ID, create a fresh policy, replay warmup→pre→scan→post without resets, capture boundary snapshots/deltas, write sidecars and integrity, validate frozen summary, promote bundle and publish summary last. Exceptions clean only owned incomplete output; existing bundles/locks/user files remain. New runs always start empty. Hard-crash orphans have no completion marker and require inspection/new attempt root.

## 6. Raw schema and paths

Example root summary: `data/s3-development/smoke-01/raw/sim/cluster052-sim-c05-s25/lru_all/run_1.json`. Sibling directory `run_1/` holds `requests.jsonl.gz`, `events.jsonl.gz`, `snapshots.json`, `windows.json`, `metrics.json`, `integrity.json`. Root/request/phase/snapshot records validate unchanged frozen v2 definitions. Extra deterministic metrics live in sidecars, linked through `system_measurements`, alongside DEVELOPMENT_ONLY/environment/source metadata. All numbers link to raw evidence; compact smoke evidence retains byte sizes and hashes of every file including summary/integrity.

The frozen root requires fixture_only=false and core phase lengths. Tiny fixtures use an explicit tests-only adapter through the identical replay, with FIXTURE_ONLY sidecars and no fabricated research root record. No schema/config workaround was introduced. DB/HTTP/timing/percentile metrics not measured by SIM remain null with named reasons.

## 7. Original fixture

Actual shared CSV, B=2500, 10 requests/8 measured. See `docs/s3/fixtures.json` and unit/JUnit logs.

| Policy | Total misses | Measured misses | Total hits | Basis |
|---|---:|---:|---:|---|
| lru_all | 6 | 5 | 4 | Shared golden outcomes + independent oracle |
| lru_twohit | 6 | 4 | 4 | Shared golden outcomes + independent oracle |
| lfu_all | 5 | 4 | 5 | Independent timestamp/frequency oracle |

Every request, mutation, scalar, boundary snapshot and phase peak cross-checked. Historical artificial fixture latency expectations were not copied into SIM outputs.

## 8. Counterexample

`aabbaabb`, B=2200, 1024-byte payloads, one-byte ASCII keys, test adapter phases 2/2/2/2. No minimum budget adjustment.

| Policy | Misses | Hits |
|---|---:|---:|
| lru_all | 2 | 6 |
| lru_twohit | 8 | 0 |
| lfu_all | 2 | 6 |

LFU checked independently. No expected results transferred from another policy.

## 9. Phase accounting

Warmup retained in state/counters and excluded from measured totals. Original fixture: all=10, warmup=2, measured=8; core: all=60000, warmup=10000, measured=50000. Tests compare counter deltas and bytes independently, request-by-request across boundaries. All-hit measured example has 6 hits/0 misses after warmup while final counters retain all 8 requests. Empty phases reject per frozen core semantics. Controlled-clock test verifies phase end at final payload completion, excluding final logging/boundary work; measured duration sums only pre/scan/post.

## 10. Independent cross-check

90 randomized cases: all 3 policies × B={100,700,2500} × seeds 0–9, six ASCII/Unicode/long keys, stable variable payload sizes including oversize, independently random positive phase lengths. **5085 requests** cross-checked against the existing plain-dict/list timestamp/min-victim oracle, with independently recomputed byte costs and payload bytes. Compared every hit, payload digest, mutation, scalar, snapshot, phase delta and peak. Fixture and core integration checks are additional. No discrepancy found in policy decisions.

## 11. Memory

Private fixed-size scalar reads and two-integer mutation callbacks avoid per-request full snapshots/key sorts. Exactly five full snapshots/run verified for each policy. Observer detaches after replay/error. Every request/mutation checks bounds and identities; reference independently checks mutations. Regression B=1000 begins with 1000-byte resident cost, then replaces it with a 66-byte entry: phase peaks `[1000,1000,66,66]`, global peak 1000. This proves opening state inclusion and that phase peaks are not global-peak deltas. Randomized tests cover resident/ghost evictions and full logical removed bytes. Whole-process RSS is separately sampled, not a logical-cache or continuous allocation peak.

## 12. Hot set and recovery observations

Tested top ceil(1%) including 101 distinct keys, frequency/lexical ties, pre/scan/post presence, retained-from-pre set, explicit whole-hot and resident-pre denominators, zero-denominator null reasons, complete/partial fixture windows and exact core boundaries. Core has 30×1000-request post windows. Real smoke records matched no-scan descriptor/hash/repeat identity. Recovery stays null+pending S6; no recovered/censored verdict, pre-average substitute or control execution invented.

## 13. Deterministic rerun

Independent fixture runs for all three policies yield identical scientific counters/phase metrics, hit sequences, compressed request/event bytes, memory evidence, snapshots, windows, metrics and checksums. The public 60000-request synthetic development input is also replayed twice through fresh two-hit instances with identical deterministic artifacts. Runtime/UTC/CPU/RSS/environment remain operational and are not compared byte-for-byte. Gzip mtime=0/empty filename; JSON sorted compact UTF-8/LF, no NaN.

## 14. Real-data smoke — DEVELOPMENT ONLY

Preselected `cluster052-sim-c05-s25`, B=1466625, 25% scan, 60000 requests, repeat 1, one run per policy. All 180000 request/event pairs streamed and checked, every request validated against frozen schema, plus all phases/snapshots, memory, hashes and windows. Workload SHA: `8e0bac6f9ddf49bcb07cfa4fe512462b72abb4370e9e80c2cff097fd0b10e297`. Source/manifest/index/config links retained.

| Policy | All / measured modeled reads | API elapsed s | Raw bytes | Sampled process RSS bytes |
|---|---:|---:|---:|---:|
| lru_all | 38217 / 32095 | 4.9336123 | 6535702 | 57036800 |
| lru_twohit | 42099 / 34907 | 4.4633165 | 7564321 | 57569280 |
| lfu_all | 44453 / 38276 | 4.4733511 | 6442493 | 57511936 |

These are development counters/capacity evidence, not research findings or actual PostgreSQL SELECTs. No outcome-based selection, condition changes or official matrix. Actual run metadata honestly records precommit S2 HEAD with dirty worktree and exact current S3 source hashes; review verifies those hashes still match final implementation.

## 15. Actual runtime/storage and estimates

Three API runs total 13.8703s, raw total 20542516 bytes. Replay wall spans are 3.8829–3.9017s; API elapsed includes validation/publication. Subsequent exhaustive audits total 82.4541s and are reported separately. Compression retains request-level evidence and scalar/mutation events; sampled RSS about 57.0–57.6 MB includes interpreter/input/logging.

Unchanged planned matrix: 2 traces×3 capacities×4 scan levels×3 policies×5 repeats=360 runs/21.6 million requests. Illustrative extrapolation, 120 runs per policy times that policy's single observation: **1664.43s (27.74min), 2465101920 bytes (2.47GB decimal)**. Observed min/max envelope: 1606.79–1776.10s (26.78–29.60min), 2.319–2.723GB. Excludes audit/orchestration; not a guarantee for other conditions/hardware or a pilot acceptance. No evidence/repeats/scenarios dropped. Use later pilot for reliable capacity planning.

## 16. Verification commands and actual results

`docs/s3/commands.json`, text logs and JUnit retain outcomes. Final commands:

```text
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m pytest tests/test_simulator.py tests/test_simulator_integration.py -q --junitxml=docs/s3/focused.xml
.venv/Scripts/python.exe -m pytest -q tests/test_simulator.py::test_phase_clock_ends_at_completion_before_final_evidence_write
.venv/Scripts/python.exe -m pytest -q --junitxml=docs/s3/final.xml -o junit_family=xunit1
.venv/Scripts/python.exe scripts/run_simulation_smoke.py --output-dir data/s3-development/smoke-01 --evidence-path docs/s3/development_smoke.json
.venv/Scripts/python.exe docs/s3/capture_fixtures.py
.venv/Scripts/python.exe docs/s3/check_stage.py
.venv/Scripts/python.exe -m pip check
git diff --check
git diff --cached --check
```

Baseline **329 passed/34.53s**. Initial unit attempt: collection failed (exit 1, excerpt retained); next unit attempt **1 failed/108 passed/9.21s**, wrong extra LFU assertion. Intermediate focused **156 passed/23.52s**. Expanded focused **163 passed/23.37s**, followed by timing regression **1 passed/0.91s**. Intermediate full **492 passed/55.34s** retained; final full **493 passed/55.57s**, no failures/errors/skips, exit 0. Baseline 329 regressions retained; 164 S3 cases added. Smoke, fixture capture and review exit 0. Pip check: no broken requirements; existing 47 exact pins unchanged. Final whitespace/publication checks and live Git status are captured during publication; a formatting-only log cleanup does not alter test outcomes.

## 17. Bugs and corrections

New-test package import corrected after collection failure. An unsubstantiated extra LFU assertion said 4 total misses; independent oracle and simulator both showed 5. Corrected only that assertion and verified measured misses=4. No production policy mismatch found. Review identified that final phase timing was after logging and moved it to final payload completion, with a controlled-clock regression. No fabricated pre-fix timing test failure claimed. S1 needed private mutation/scalar visibility for correct efficient phase peaks; minimum technical change is regression-covered. Failure evidence remains under docs/s3.

## 18. AI log

AI-LOG.md records actual changed instrumentation/replay, payload extraction, fixture/schema decision, pending recovery decision, test-authoring failures, timing review and real smoke. No invented rejected proposal, human signoff or clean-candidate benchmark provenance.

## 19. Commit/push and security

Stage commit message: `feat: implement deterministic cache trace simulation`, after successful relevant tests. Publish only to `origin/feat/research-core`, no force-push/history rewrite or merge. Final handoff gives verified local=remote SHA, clean tree/tracking and unchanged main. `check_stage.py` verifies all eight frozen artifact hashes, 25 unchanged baseline files (old tests/fixtures, dependency inputs and S2 metadata/parser/storage), current smoke source/raw integrity and publication patterns. No credential/private-key/environment/large raw-data findings. Large downloaded/generated/smoke files stay ignored; no official results fabricated. Review details in `docs/s3/review.json`.

## 20. Limitations/blockers

No S3 blocker. Sequential immutable read model; no real DB/HTTP performance measurement. Logging/validation overhead affects actual simulation runtime; RSS is sampled whole-process, and validated requests are held in memory. Hard crashes can leave an orphan lock/bundle without completed summary. Scientific source authentication requires linked S2 provenance; companion-free inputs are explicitly integrity-only development evidence. Recovery comparison is pending S6, official candidate/pilot gates remain future work. No independent Hậu QA implied. No PostgreSQL service, driver, full benchmark CLI, evaluation pipeline, official benchmark, main merge or S4 implementation.

## 21. Verdict

**S3 PASS** for the authorized implementation, fixture/oracle/determinism/raw-schema checks and three fixed-condition development smokes, with publication status verified in the final handoff. Stop after S3.
