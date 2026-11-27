# Technical contract — frozen G0 scientific definitions, version 2
Established from Kit V4 and the explicitly approved S0.1 decisions (CONTRACT_DECISIONS.md). Contract/config/new descriptor/raw schema version = 2. S0 findings are resolved; historical S0 evidence stays immutable. Scientific definitions are frozen for implementation; S7 execution/candidate freeze and independent QA remain future gates. SCHEMA.md and schemas/contract.schema.json define required v2 fields and invariants. Semantic changes require agreement, version bump and matching fixtures/config. Sole core owner: Công.

## Repo layout / sole source owner: Công
```
seminar-cache-pollution/
  README.md REPORT.md TALK.md AI-LOG.md SELF_ASSESSMENT_REPORT.md slides.pdf
  pyproject.toml requirements.lock docker-compose.yml .gitignore   # Công
  docs/CONTRACT.md EXPERIMENT_PROTOCOL.md REFERENCES.md             # frozen/shared
  docs/DATASET.md CLAIMS.md                                       # Công
  docs/POLICIES.md                                                # Công
  docs/DB_SETUP.md                                                # Công
  data/manifest.json normalized/ workloads/                       # Công
  src/cachepol/trace.py workload.py                               # Công
  src/cachepol/policies.py simulator.py                           # Công
  src/cachepol/service.py db.py driver.py                          # Công
  measure/aggregate.py plots.py verify.py                         # Công
  measure/__init__.py __main__.py                                 # Công
  measure/scenarios.json                                         # frozen/shared
  tests/test_trace.py test_workload.py test_aggregate.py test_verify.py  # Công
  tests/test_policies.py test_simulator.py                        # Công
  tests/test_service.py test_driver.py test_cli.py                 # Công
  tests/fixtures/                                                # frozen/shared
  results/manifests/ raw/ summary.csv phase_windows.csv figures/ claims.csv
```
Công owns all executable code, dependency lock, CLI, tests and compose. Hậu owns official run evidence, independent QA and reproduction; Thịnh owns claims review, REPORT, slides/TALK, FB and packaging; Hậu validates the final package. See docs/HANDOFF_CONTRACT.md. No competing edits; separate run outputs and release documentation. Per-person AI-log records only actual work. Use editable package, `python -m` from root. No secrets, huge archives, or machine-specific paths. Keep published raw logs, compressed if needed.

## Module boundary and integration adapters
These callable signatures are part of this initial contract, implement them without circular imports. Công invokes all lazily; pure modules must not import service or CLI. CLI takes an explicit output root; no side effects at import.
- Công: `cachepol.workload.prepare(config: dict, data_dir: Path, *, offline: bool=False) -> list[dict]` returns ordered scenario descriptors; Công writes workload files and manifest; use relative paths rooted at data_dir. Descriptor keys: `scenario_id`, `layer` (`sim` or `db`), `trace_id`, `capacity_fraction`, `scan_fraction`, `actual_scan_fraction`, `budget_bytes`, `workload_path`, `workload_sha256`, `phase_lengths`, `seed`, `policies` (list), `repeats`, `concurrency`, `offered_rps`, `config_sha256`, plus all v2 RNG/budget/recovery fields enumerated in SCHEMA.md and the scenario_descriptor schema; DB descriptor only for primary trace. All paths resolve under stated root, never local absolute paths in persisted manifest. Use separate layer-specific scenario IDs; same scenario/workload hash per policies and repeats.
- Công: `cachepol.simulator.run(scenario: dict, workload_path: Path, policy_name: str, repeat: int, output_dir: Path) -> dict`; writes sim raw JSON and request/window data per schema; returns run summary. No import of workload module; CSV direct. `cachepol.policies.create_policy(...)` as below.
- Công: `cachepol.driver.run(scenario: dict, workload_path: Path, policy_name: str, repeat: int, output_dir: Path) -> dict`; writes DB raw + per-request logs, returns summary. Service factory accepts `policy_factory` for unit tests, defaults to real `create_policy` only when running integrated. Công handles reset/seed/prewarm/start/stop per run and no concurrency for core. No stub on reproduce.
- Công: `measure.aggregate.run(results_dir: Path) -> Path`, `measure.plots.run(results_dir: Path) -> list[Path]`, `measure.verify.run(results_dir: Path, *, profile: str='core') -> None` (raise on invalid/missing; CLI returns nonzero). Run fixture-level functions independently before G2. `verify` reads frozen expected scenario index and raw, not just rows that happen to exist. `claims.csv` columns `claim_id,metric,unit,layer,scenario_id,policy,statistic,value,raw_paths,summary_row,figure_path` + comparison keys as needed.
- Output directory argument is per-experiment root (e.g. results/experiment_id); runs nested by `raw/<layer>/<scenario>/<policy>/run_<n>.json`. Each runner must fail if target exists or use explicit attempt IDs; orchestrator tracks selected paired attempt manifest. Công records actual commit and run metadata; all runners receive same frozen descriptor/config hash. Fixture directory never copied to research raw.

## Data interchange
Normalized CSV (UTF-8, header): `seq,ts_s,key,size_bytes`; seq contiguous 0-based, timestamp nondecreasing source order or documented original order, key stable string `real:<cluster>:<id>`, positive int size. GET-only immutable objects. `size_bytes` = deterministic per-key canonical size (first positive recorded size; if no positive record, fixed 1024 B and flag in manifest); no future frequency info to policy. Canonical object sizing is offline preprocessing disclosed, not online prediction. Core fixed-size scenario sets all sizes 1024 B (raw sizes preserved in normalized). DB payload exactly effective size (BYTEA) and key, deterministic content; simulation variable-size extension use normalized size plus explicit logical metadata cost; oversized objects bypass cache.

Workload CSV: `seq,phase,key,size_bytes,is_scan,source_seq`; phase warmup/pre/scan/post; is_scan 0/1; source_seq blank for generated scan; scan namespace `scan:<workload_group_id>:<seed>:<i>` (i is scan-phase offset; workload_group_id excludes capacity/policy/repeat) never repeats or collides. Same exact file for all policies and repeats; config ID + SHA256. No future lookahead in cache. Each policy fresh for each run, state flows across phases (no resets within run). DB preloaded all keys before replay. Workloads non-policy-dependent. Do not shuffle trace order.

Manifest JSON (minimum): schema_version, source_url, source_commit_or_version, source_file, sha256_source_or_prefix, normalized_sha256, acquisition_date, license, format, source_rows_read, rows_kept, dropped_by_reason, positive_size_missing_count, unique_keys, singleton_object_fraction, singleton_request_fraction, size_p50_bytes, size_p95_bytes, time_span_s, preprocessing, scenario_id, workload_sha256, seed, phase_lengths, actual_scan_fraction, budget_bytes, software_versions, hardware, commit, config_sha256. Source/prefix SHA must specify exactly what was hashed. Save dataset manifest separately from run manifest. New generated manifests use schema_version=2 and contract_version=2 and retain all effective descriptor fields (nominal/effective minimum adjustment, RNG fingerprints and layer recovery settings). See SCHEMA.md.

## Policy interface — Công implements and consumes
```python
@dataclass(frozen=True)
class Lookup:
    hit: bool
    value: bytes | None

@dataclass(frozen=True)
class InsertResult:
    admitted: bool
    evictions: int
    evicted_bytes: int

class Policy:
    def lookup(self, key: str) -> Lookup: ...
    def complete_miss(self, key: str, value: bytes) -> InsertResult: ...
    def snapshot(self) -> dict: ...

def create_policy(name: str, budget_bytes: int, ghost_fraction: float = 0.10) -> Policy: ...
```
Names `lru_all`, `lru_twohit`, `lfu_all`, optional `no_cache`. No direct PG/API in policy. `lookup` increments requests + hit/miss and updates eviction recency on hits only; miss does not modify ghost until `complete_miss` (ordered by completion in concurrent mode, explicitly document). Each lookup miss has exactly one successful complete_miss OR one error (no insert). If key inserted by another request in meantime, complete_miss does not duplicate memory nor create a new eviction; record existing as admitted true, zero evictions, touch recency only (including LFU: do not increase frequency), do not increment admissions; DB still counts actual SELECT. Caller owns exactly-once completion; no unbounded request-history registry is permitted. Single-thread policy protected externally in service. Sim uses identical policy code with byte payload objects; use interned same-length bytes to avoid huge allocator overhead, label sim latency not real; logical budget uses len(value) not Python allocation size. Do not derive production memory from interned payloads.

## Policy semantics, fairness
Factory validation: budget_bytes is a positive integer and rejects bool. ghost_fraction is finite, strictly between 0 and 1 (bool rejected); core is 0.10, nondefault values require explicit ablation. Treat declared fractions as exact decimal rationals for partition/budget floors, not floating-point approximations. Validation applies even for admit-all policies.

- Logical costs: cache entry `len(value)+len(key.encode('utf-8'))+64` bytes (64 is modeled overhead, not measured RSS); ghost entry `len(key.encode('utf-8'))+32`. LFU count/tie metadata included in 64 approximation; all policies also report actual process RSS separately. Total budget B across resident+ghost; for two-hit reserve floor(B*ghost_fraction) ghost (core 0.10); resident budget B minus reserve. Baseline/LFU use all B for resident. Fixed partition conservatively charges metadata, compare optional equal resident budgets only as secondary labeled ablation (larger total budget for two-hit). Ghost is bounded LRU set; insertion evicts oldest until fits. Never allow one entry > its partition. Report unused ghost reserve. No unbounded frequency dict.
- LRU admit all: hit touch MRU; miss insert if fits, evict oldest until fits. LFU admit all: least count (count starts 1 on insert, increments on hit); ties oldest last access; counts only resident keys; bounded implementation via OrderedDict frequency buckets or heap with bounded stale entries; no future knowledge. LFU is supplementary; avoid O(n) eviction for large runs; if simple slow version, limit LFU experiments and state complexity.
- Two-hit: same LRU resident; on completed miss, if key already resident follow rule above. If value oversized bypass (no ghost). If key in ghost remove ghost then admit; otherwise add ghost, skip insertion. Ghost removal on admission; after resident eviction next access is first miss again. Ghost expiry is LRU capacity not TTL. Ghost entries too big bypass; expose rejection. Hitting resident never updates ghost. Ghost evictions are not resident evictions. Track `admissions`, `admission_rejects`, reason-specific rejects, `completed_misses`, `duplicate_completions`, `evictions`, `evicted_bytes`, `ghost_evictions`, `ghost_evicted_bytes`, `resident_bytes`, `ghost_bytes`, `peak_logical_bytes`, `resident_keys`, `ghost_keys`, `unused_ghost_reserve_bytes`, `requests`, `hits`, `misses`; assert bytes <= B always. Value length + key lengths fixed. `snapshot()` is a detached JSON-serializable copy with sorted string lists for resident_keys and ghost_keys, no state references and no mutation of recency/frequency/counters; separate error accounting outside policy.
- API response body same for all policies (payload base64 or raw bytes; choose raw bytes). Verify SHA or length at client (all or sample predeclared). No local bypass, TTL, background eviction, artificial sleep, batch SQL or coalescing in primary. Avoid interpreting concurrent completion order as strict trace replay.

## Frozen accounting, snapshot and workload details
`lookup` increments requests and exactly one of hits/misses; complete_miss never increments them again. Admissions count only new resident insertions. A duplicate completion returns admitted=true, evictions=0, evicted_bytes=0, touches recency without LFU frequency/admission increment. Rejections count completed misses declined admission exactly once: first-touch, oversized resident, or oversized ghost. Existing resident is checked first; oversized resident bypass changes no ghost; ghost hit removes its marker then admits; too-large ghost marker bypasses; otherwise insert ghost marker and count first-touch rejection. DB errors do not call complete_miss or increment rejects. Resident eviction bytes include payload+UTF-8 key+64; ghost capacity eviction bytes include UTF-8 key+32. Ghost removal for admission is not an eviction. SCHEMA.md defines counter invariants and phase aliases.

Hot set: top ceil(1% of distinct pre keys), at least one if nonempty, sorted frequency descending/key ascending; evaluation-only. Phase logical peak includes opening state and all mutations, never subtraction of global peaks. Maintain scalar bytes in O(1), collect resident/ghost key lists at phase boundaries rather than every request. Snapshot list ordering does not expose recency.

Python 3.12.5, seed 20261127; local Random(seed).shuffle once over scan offsets, nested permutation prefixes per scan fraction, identity seed derivation, invariant across policies/capacities/repeats. Exact recipe/fingerprints and minimum budget formula are frozen in SCHEMA.md and EXPERIMENT_PROTOCOL.md. All policies share effective total B; generated keys never enter the base working-set calculation.

## HTTP/DB interface — Công
`GET /items/{key}` (URL encode key, use path converter if needed), 200 raw bytes + `X-Cache: HIT|MISS`, non-200 error. GET `/health` DB connectivity. Local control endpoint `/stats` returns snapshot + `db_select_attempts`, `db_select_ok`, `db_errors`, optional `db_query_ms` samples; restrict local. No timed control requests within measurement phases except phase boundaries. `SELECT payload FROM items WHERE key=%s` parameterized, one per miss, seed all distinct keys before runs; DB query counters increment only inside timed read path, exclude seed/health; track failures. DB pool fixed, one server worker. DB server prewarm identically using deterministic full table scan before each run (or fixed prewarm sequence); clear application cache by restart, not destructive global flush. Note OS/PG caches are warm and policy state fresh. Counter snapshots delta by phase. Use measured process RSS and CPU (API + DB if available, separate units/source). Client measures monotonic scheduled-to-completion (queue included) and send-to-completion separately. Fixed arrival schedule and concurrency cap; log backlog/errors. Core serial mode uses request order; parallel mode use same offered schedule across policies, not closed-loop if claiming fixed load. Avoid silent dropped arrivals; timeouts tracked.

## Results schema v2 (immutable per run)
`results/raw/<layer>/<scenario_id>/<policy>/run_<n>.json` plus referenced compressed request/window logs; all new research evidence uses schema_version=2 and contract_version=2. Full required field definitions are in SCHEMA.md and schemas/contract.schema.json ($defs: scenario_descriptor, snapshot, request, phase_summary, recovery, recovery_aggregate, run, configuration). Existing fixture-only v1 raw_example is intentionally incomplete and cannot be accepted as research raw. No missing metadata may be synthesized.

Run includes actual scenario/config/workload hashes, candidate commit, repeat, status, seed, settings, timings, phase summaries, measurements and errors. Keep unavailable measurements null with named reasons. Policy reject/eviction counters adapt explicitly to phase rejects/resident_evictions; ghost counters remain separate. Warmup counters/state retained, measured totals only pre+scan+post. Per-phase peaks include opening state and mutations; never subtract global maxima.

Use perf_counter_ns integer process-local ns. Serial HTTP latency_ms=(end_ns-start_ns)/1e6; send-to-end is http_roundtrip_ms, never mislabeled server service_ms. Server service_ms and PG db_query_ms only when separately instrumented. Simulation DB/HTTP measurements are null+reason. Phase wall interval starts just before first dispatch after controls and ends immediately after final completion/failure; duration_s is ns difference/1e9. measured_wall_s=sum(pre,scan,post durations), excluding warmup/control/seed/health/prewarm. wall_s is the full workload span including warmup/possible boundary controls, not the measured throughput denominator. Throughput=successful measured requests/measured_wall_s. Nearest-rank p50/p95/p99 uses successful content-valid HTTP requests; failure rate separately uses all issued requests. Actual SELECT attempts/1000 includes failed attempts over all issued; SIM reports modeled misses/1000 only.

Recovery is a run-level post-only object, replacing v1 phase recovery fields. SIM windows 1000/post 30000, DB windows 200/post 6000, three consecutive nonoverlapping windows each >=0.95 times matched no-scan control window. Count post requests through the end of the third window, flag zero-control trivial thresholds and report absolute hit-rate gaps. If no triple, recovery_requests=null, recovery_censored=true, censor limit=post length. Median only over recovered runs with recovered/censored counts. No direct equivalence between layers' request counts. SCHEMA.md defines paired-control identity and unavailable-control handling.

## Commands (implement these exact commands; Kit itself does not implement them)
```
python -m pip install -r requirements.lock
python -m pip install -e . --no-deps
python -m pytest -q
python -m measure prepare
python -m measure smoke
python -m measure reproduce --profile core
python -m measure reproduce --profile core --offline
python -m measure aggregate --results results
python -m measure verify --results results
```
`prepare` invokes Công data adapter to download/checksum pinned data and build workload; Công seeds DB as needed; `reproduce` orchestrates prepare + DB startup/health + sim + DB + aggregation + verify, no manual log editing; prints table. Docker Compose startup automatic or documented prerequisite. `--offline` requires cached inputs, fails explicitly if missing. `smoke` fixture only (not research). Results directories unique by experiment ID or fail if would overwrite. Resume failed runs with new attempt ID; record exclusions. Nonzero on missing required runs/errors/invariant violation. Optional `--profile sim-only` outputs separate label; no real DB claims.
