# Technical contract — G0 initialization, version 1
Established from Kit V4 in a new repository under the user S0 instruction. No prior repository contract exists. Scientific semantics below are retained; open findings are recorded in CONTRACT_AUDIT.md. This is a reference freeze, not final experiment approval. Semantic changes require agreement, version bump and matching fixtures/config. Sole core owner: Công.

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
- Công: `cachepol.workload.prepare(config: dict, data_dir: Path, *, offline: bool=False) -> list[dict]` returns ordered scenario descriptors; Công writes workload files and manifest; use relative paths rooted at data_dir. Descriptor keys: `scenario_id`, `layer` (`sim` or `db`), `trace_id`, `capacity_fraction`, `scan_fraction`, `actual_scan_fraction`, `budget_bytes`, `workload_path`, `workload_sha256`, `phase_lengths`, `seed`, `policies` (list), `repeats`, `concurrency`, `offered_rps`, `config_sha256`; DB descriptor only for primary trace. All paths resolve under stated root, never local absolute paths in persisted manifest. Use separate layer-specific scenario IDs; same scenario/workload hash per policies and repeats.
- Công: `cachepol.simulator.run(scenario: dict, workload_path: Path, policy_name: str, repeat: int, output_dir: Path) -> dict`; writes sim raw JSON and request/window data per schema; returns run summary. No import of workload module; CSV direct. `cachepol.policies.create_policy(...)` as below.
- Công: `cachepol.driver.run(scenario: dict, workload_path: Path, policy_name: str, repeat: int, output_dir: Path) -> dict`; writes DB raw + per-request logs, returns summary. Service factory accepts `policy_factory` for unit tests, defaults to real `create_policy` only when running integrated. Công handles reset/seed/prewarm/start/stop per run and no concurrency for core. No stub on reproduce.
- Công: `measure.aggregate.run(results_dir: Path) -> Path`, `measure.plots.run(results_dir: Path) -> list[Path]`, `measure.verify.run(results_dir: Path, *, profile: str='core') -> None` (raise on invalid/missing; CLI returns nonzero). Run fixture-level functions independently before G2. `verify` reads frozen expected scenario index and raw, not just rows that happen to exist. `claims.csv` columns `claim_id,metric,unit,layer,scenario_id,policy,statistic,value,raw_paths,summary_row,figure_path` + comparison keys as needed.
- Output directory argument is per-experiment root (e.g. results/experiment_id); runs nested by `raw/<layer>/<scenario>/<policy>/run_<n>.json`. Each runner must fail if target exists or use explicit attempt IDs; orchestrator tracks selected paired attempt manifest. Công records actual commit and run metadata; all runners receive same frozen descriptor/config hash. Fixture directory never copied to research raw.

## Data interchange
Normalized CSV (UTF-8, header): `seq,ts_s,key,size_bytes`; seq contiguous 0-based, timestamp nondecreasing source order or documented original order, key stable string `real:<cluster>:<id>`, positive int size. GET-only immutable objects. `size_bytes` = deterministic per-key canonical size (first positive recorded size; if no positive record, fixed 1024 B and flag in manifest); no future frequency info to policy. Canonical object sizing is offline preprocessing disclosed, not online prediction. Core fixed-size scenario sets all sizes 1024 B (raw sizes preserved in normalized). DB payload exactly effective size (BYTEA) and key, deterministic content; simulation variable-size extension use normalized size plus explicit logical metadata cost; oversized objects bypass cache.

Workload CSV: `seq,phase,key,size_bytes,is_scan,source_seq`; phase warmup/pre/scan/post; is_scan 0/1; source_seq blank for generated scan; scan namespace `scan:<scenario>:<seed>:<i>` never repeats or collides. Same exact file for all policies and repeats; config ID + SHA256. No future lookahead in cache. Each policy fresh for each run, state flows across phases (no resets within run). DB preloaded all keys before replay. Workloads non-policy-dependent. Do not shuffle trace order.

Manifest JSON (minimum): schema_version, source_url, source_commit_or_version, source_file, sha256_source_or_prefix, normalized_sha256, acquisition_date, license, format, source_rows_read, rows_kept, dropped_by_reason, positive_size_missing_count, unique_keys, singleton_object_fraction, singleton_request_fraction, size_p50_bytes, size_p95_bytes, time_span_s, preprocessing, scenario_id, workload_sha256, seed, phase_lengths, actual_scan_fraction, budget_bytes, software_versions, hardware, commit, config_sha256. Source/prefix SHA must specify exactly what was hashed. Save dataset manifest separately from run manifest.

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
Names `lru_all`, `lru_twohit`, `lfu_all`, optional `no_cache`. No direct PG/API in policy. `lookup` increments requests + hit/miss and updates eviction recency on hits only; miss does not modify ghost until `complete_miss` (ordered by completion in concurrent mode, explicitly document). Each lookup miss has exactly one successful complete_miss OR one error (no insert). If key inserted by another request in meantime, complete_miss does not duplicate memory nor create a new eviction; record existing as admitted true, zero evictions, touch recency; DB still counts actual SELECT. Single-thread policy protected externally in service. Sim uses identical policy code with byte payload objects; use interned same-length bytes to avoid huge allocator overhead, label sim latency not real; logical budget uses len(value) not Python allocation size. Do not derive production memory from interned payloads.

## Policy semantics, fairness
- Logical costs: cache entry `len(value)+len(key.encode('utf-8'))+64` bytes (64 is modeled overhead, not measured RSS); ghost entry `len(key.encode('utf-8'))+32`. LFU count/tie metadata included in 64 approximation; all policies also report actual process RSS separately. Total budget B across resident+ghost; for two-hit reserve floor(0.1*B) ghost; resident budget B minus reserve. Baseline/LFU use all B for resident. Fixed partition conservatively charges metadata, compare optional equal resident budgets only as secondary labeled ablation (larger total budget for two-hit). Ghost is bounded LRU set; insertion evicts oldest until fits. Never allow one entry > its partition. Report unused ghost reserve. No unbounded frequency dict.
- LRU admit all: hit touch MRU; miss insert if fits, evict oldest until fits. LFU admit all: least count (count starts 1 on insert, increments on hit); ties oldest last access; counts only resident keys; bounded implementation via OrderedDict frequency buckets or heap with bounded stale entries; no future knowledge. LFU is supplementary; avoid O(n) eviction for large runs; if simple slow version, limit LFU experiments and state complexity.
- Two-hit: same LRU resident; on completed miss, if key already resident follow rule above. If value oversized bypass (no ghost). If key in ghost remove ghost then admit; otherwise add ghost, skip insertion. Ghost removal on admission; after resident eviction next access is first miss again. Ghost expiry is LRU capacity not TTL. Ghost entries too big bypass; expose rejection. Hitting resident never updates ghost. Ghost evictions are not resident evictions. Track `admissions`, `admission_rejects`, `evictions`, `evicted_bytes`, `resident_bytes`, `ghost_bytes`, `peak_logical_bytes`, `resident_keys`, `ghost_keys`, `requests`, `hits`, `misses`; assert bytes <= B always. Value length + key lengths fixed. `snapshot()` has no mutation; separate error accounting outside policy.
- API response body same for all policies (payload base64 or raw bytes; choose raw bytes). Verify SHA or length at client (all or sample predeclared). No local bypass, TTL, background eviction, artificial sleep, batch SQL or coalescing in primary. Avoid interpreting concurrent completion order as strict trace replay.

## HTTP/DB interface — Công
`GET /items/{key}` (URL encode key, use path converter if needed), 200 raw bytes + `X-Cache: HIT|MISS`, non-200 error. GET `/health` DB connectivity. Local control endpoint `/stats` returns snapshot + `db_select_attempts`, `db_select_ok`, `db_errors`, optional `db_query_ms` samples; restrict local. No timed control requests within measurement phases except phase boundaries. `SELECT payload FROM items WHERE key=%s` parameterized, one per miss, seed all distinct keys before runs; DB query counters increment only inside timed read path, exclude seed/health; track failures. DB pool fixed, one server worker. DB server prewarm identically using deterministic full table scan before each run (or fixed prewarm sequence); clear application cache by restart, not destructive global flush. Note OS/PG caches are warm and policy state fresh. Counter snapshots delta by phase. Use measured process RSS and CPU (API + DB if available, separate units/source). Client measures monotonic scheduled-to-completion (queue included) and send-to-completion separately. Fixed arrival schedule and concurrency cap; log backlog/errors. Core serial mode uses request order; parallel mode use same offered schedule across policies, not closed-loop if claiming fixed load. Avoid silent dropped arrivals; timeouts tracked.

## Results schema (immutable per run)
`results/raw/<layer>/<scenario_id>/<policy>/run_<n>.json` summary + compressed JSONL or CSV per request/window. Each run includes schema_version, scenario_id, layer (sim|db), policy, repeat (1..5), status (ok|failed), seed, workload_sha256, config_sha256, commit, started_utc, wall_s, budget_bytes, actual_scan_fraction, concurrency, offered_rps (null serial), phase summaries, system measurements, error messages. Raw request: `seq,phase,key,is_scan,size_bytes,hit,db_select_attempted,db_select_ok,status,scheduled_ns,start_ns,end_ns,latency_ms,service_ms` (sim no real DB/latency fields: null; may add policy_cpu_ns explicitly measured). Each run phase summary: request_count, successes, errors, hits, misses, requested_bytes, hit_bytes, db_select_attempts, db_select_ok, admissions, rejects, resident_evictions, peak_logical_bytes, peak_rss_bytes, latency samples or referenced raw, cpu_s, duration_s, recovery_requests (nullable), recovery_censored (bool). Sim uses `modeled_backend_reads` not db counter. Do not invent values for unavailable metric: null + reason. `verify` checks invariants and raw recomputation.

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
