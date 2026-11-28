# Deterministic sequential simulation (S3)

The simulator models cache lookups and backend reads. It does not measure PostgreSQL performance. Every miss models one backend read, obtains deterministic immutable bytes, and completes the miss once. No PostgreSQL, HTTP, artificial delay, service, driver, evaluation pipeline or measurement CLI is used.

## Interface and boundaries

```python
from pathlib import Path
from cachepol.simulator import run

summary = run(
    scenario=descriptor,                 # exact S2 descriptor
    workload_path=Path("data") / descriptor["workload_path"],
    policy_name="lru_all", repeat=1,
    output_dir=Path("data/s3-development/my-fresh-attempt"),
)
```

`run(scenario: dict, workload_path: Path, policy_name: str, repeat: int, output_dir: Path) -> dict` is the frozen public interface. It uses S1 `create_policy` and reads S2 CSV directly; it never imports the workload generator or trace parser. The unchanged payload rule is shared through pure `payloads.py`: SHA256 of UTF-8 key repeated and truncated to the requested length. S2 still exports `workload.payload_for_key` for compatibility.

Before creating output or a policy, validate the frozen descriptor, SIM layer, enabled policy, native integer identifiers/budgets, repeat range, effective configuration hash, all budget relationships, safe run/path components, full CSV hash and exact row count. Validate contiguous zero-based IDs, phase boundaries, immutable key sizes, real/generated namespaces, scan offsets and uniqueness, source sequence, 1024-byte core payload and replacement count/fingerprint. The runner checks the supplied effective budget against the descriptor relationships; it never repairs inputs or increases B. If S2 manifest/index companions exist, the descriptor must equal the indexed record, payload specification and hashes must match, and the matched zero-scan control must have compatible settings. Missing one companion fails; absent companions are explicitly labeled `descriptor_and_CSV_integrity_only`, suitable for development inputs without a claim of real-source authentication.

Core descriptors retain frozen phase lengths. Tiny shared fixtures cannot be made into valid core descriptors without changing those semantics, and the frozen root run has `fixture_only=false`. Therefore the **tests-only** adapter uses the same internal replay implementation with explicit `FIXTURE_ONLY` sidecars and tiny phase lengths. It never calls the public core validator with a fabricated descriptor, writes a root research record, or changes frozen schemas. Empty phases are invalid; incomplete windows occur only in explicit fixture adapters.

## Replay and counters

One fresh policy is created per run. The four phases are replayed in order: warmup, pre, scan, post. Cache state and cumulative counters flow across every boundary; no reset occurs within a run. A lookup miss remains a miss even if its completion immediately admits the value. Evaluation-only pre frequencies are never supplied to the policy.

Full detached snapshots are taken exactly five times: initial, after warmup, after pre, after scan and after post. Phase counters are differences between cumulative scalar boundaries. `measured` totals sum pre+scan+post; `all` totals include warmup. The final policy counters include warmup. Every request checks `requests=hits+misses`, `completed_misses=misses`, completion/rejection identities, nonnegative counters and memory limits. Simulated successful payload processing is counted as a logical success; HTTP status remains null.

Metrics are backed by request outcomes, mutation evidence and boundary snapshots:

| Metric | Definition |
|---|---|
| Hit rate (%) | 100 × hits / issued requests |
| Byte hit rate (%) | 100 × hit payload bytes / requested payload bytes |
| Modeled reads | Misses, including bypassed/rejected admissions |
| Modeled reads/1000 | 1000 × misses / issued requests |
| Admissions/rejects | Counter deltas; rejection reasons retained individually |
| Resident/ghost evictions | Separate capacity-removal counters and full logical costs |
| Logical bytes | Resident payload+UTF-8 key+64; ghost UTF-8 key+32 |
| Total logical bytes | Resident bytes + ghost bytes |

Zero denominators produce null plus a named reason. Frozen phase fields map `rejects` to policy `admission_rejects`, `resident_evictions` to `evictions`. DB SELECT attempts/successes, request timing, HTTP latency, service time, DB time, percentile latencies and per-request CPU are all null with reasons. They are not copied from simulation runtime. Actual CPU seconds and process-local monotonic phase intervals are measured. The interval starts before dispatch and ends at final payload completion; it includes earlier in-window logging/checks, excludes final logging and boundary snapshot work. `measured_wall_s` sums the three measured phase intervals; `wall_s` spans all four phases including intervening controls. Neither is a PostgreSQL latency claim.

## Memory instrumentation

S1's original public snapshot required key enumeration/sorting, and its global peak alone cannot establish phase peaks. Minimal private instrumentation adds a detached constant-size `_metrics()` view and a callback after each byte-accounted insertion/removal. The public factory, policy signatures, eviction/admission rules and snapshot fields are unchanged. The observer receives only two integers, not hot-set membership or future accesses.

Each phase peak starts at the opening resident+ghost state. Each request peak starts at its opening state; callbacks record every intermediate resident/ghost byte pair, including ghost promotion/removal and eviction before insertion. No full snapshot or key sort occurs per request. Scalar access is constant in cache cardinality; logging is proportional to requests and actual mutations. Boundary snapshots alone enumerate current keys. Tests compare these mutation lists against a plain-dict/list oracle that independently recomputes byte sums.

Whole Python process RSS is sampled at phase opening/closing and every 1000 requests. The reported RSS peak is the maximum **sampled** value; it includes the prevalidated input list, interpreter and instrumentation, is not a continuous allocator peak, and is distinct from modeled cache bytes. Sampling failure gives null+reason. CPU is `process_time`, not per-policy CPU isolation.

## Hot set and post observations

After pre, select top `ceil(.01 × distinct_pre_keys)`, minimum one when nonempty, frequency descending then Python lexical key ascending. This is evaluation only; the same workload defines it for every policy. Sidecars retain the actual keys, counts and denominators:

- `present_fraction`: hot keys resident at a boundary divided by the entire pre hot set.
- `retained_fraction`: keys in both the resident pre hot subset and the boundary subset, divided by the resident pre hot subset.

These explicitly labeled observations avoid conflating presence and retention. Empty hot sets or no resident pre hot keys give null with reasons. Primary boundaries are after pre and after scan; after post is additional presence context.

Post core observations use 30 nonoverlapping 1000-request windows, zero-based index, relative start inclusive/end exclusive offsets, issued requests, hits, misses and hit rate as a fraction. Matched control scenario/hash/repeat identity comes from S2 companions. No control run is inferred or replayed automatically. Frozen run `recovery=null` and its named reason says matched-control comparison is pending S6; no recovered/censored result or pre-average substitute is invented. Fixture partial windows are explicitly marked `complete=false`.

## Immutable outputs and determinism

For experiment root `ROOT`, example paths are:

```text
ROOT/raw/sim/cluster052-sim-c05-s25/lru_all/run_1.json
ROOT/raw/sim/cluster052-sim-c05-s25/lru_all/run_1/requests.jsonl.gz
ROOT/raw/sim/cluster052-sim-c05-s25/lru_all/run_1/events.jsonl.gz
ROOT/raw/sim/cluster052-sim-c05-s25/lru_all/run_1/snapshots.json
ROOT/raw/sim/cluster052-sim-c05-s25/lru_all/run_1/windows.json
ROOT/raw/sim/cluster052-sim-c05-s25/lru_all/run_1/metrics.json
ROOT/raw/sim/cluster052-sim-c05-s25/lru_all/run_1/integrity.json
```

Root summary, request rows, phase summaries and snapshots validate frozen v2 definitions. Because the root is closed, additional deterministic counters/rates, retention and memory evidence live in linked sidecars; environment/source fingerprints and sidecar pointers live in open `system_measurements`. All current public runs are marked `DEVELOPMENT_ONLY` there. Trace ID and complete effective settings remain in the unchanged descriptor. Commit is the real source HEAD, supplemented by dirty flag and actual source file hashes; precommit runs do not pretend to use a clean future commit.

JSON uses sorted keys, compact separators, UTF-8, final LF, and rejects NaN. Request/event JSONL is gzip level 1, empty embedded filename and zero mtime. Scientific logs, metrics, snapshots, windows and their checksums are deterministic across independent reruns. UTC timestamps, CPU, wall intervals, hardware, dirty state and RSS are operational fields and need not be identical. `integrity.json` hashes every bundle data file; compact smoke evidence also hashes that file and the root summary. This is integrity checking, not cryptographic authentication.

An exclusive run lock reserves the identifier. Write to an owned temporary sibling, validate, rename the complete bundle, then atomically publish the root summary as the completion marker. Existing summary, bundle or lock is never overwritten. On an ordinary exception, remove only the owned temporary/promoted incomplete bundle after checking its resolved path stays under its parent; unrelated user files remain. A process/machine crash can leave an orphan bundle or lock without a completion marker. Preserve it for inspection and use a new attempt root; no automatic destructive crash recovery is provided. Same-filesystem rename and cooperating writers are assumed.

## Development check and capacity planning

With S2 data already prepared, choose fresh paths:

```text
.venv/Scripts/python.exe scripts/run_simulation_smoke.py --output-dir data/s3-development/smoke-01 --evidence-path docs/s3/development_smoke.json
```

The helper fixes `cluster052-sim-c05-s25` before outcomes, repeat 1, one run each of LRU/two-hit/LFU. It validates every raw request, scalar/mutation evidence, phase totals/peaks, windows and checksums. It refuses existing output/evidence paths. Large bundles stay in ignored `data/s3-development`; compact audit/runtime/storage evidence is versioned. This is not the full benchmark CLI.

The planned SIM matrix remains 360 runs/21.6 million requests. The helper extrapolates 120 times the sum of three observed run times/sizes, with a range from 360 times each observed minimum/maximum. These illustrative estimates exclude audit/orchestration and cannot predict other traces/capacities/hardware. Request/event evidence is retained under compression. For official runs, use a frozen clean candidate, dedicated process/environment and later S6/S7 validation. Do not drop scenarios/repeats or report development outcomes as findings. Known limitations: sequential immutable GET model, whole-process sampled RSS, logging overhead in runtime, in-memory validated request list, and pending matched-control recovery. S3 provides no real DB/HTTP performance evidence.
