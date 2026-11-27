# Deterministic workloads — S2

Public adapter: `cachepol.workload.prepare(config: dict, data_dir: Path, *, offline: bool=False) -> list[dict]`. It validates the frozen core configuration and CPython 3.12.5 before I/O, acquires/verifies pinned inputs, scans/parses them, writes canonical normalized slices and workload CSVs, validates all 26 descriptors with jsonschema Draft 2020-12, and publishes immutable JSON manifests. No policy imports/replay, recovery computation, database, driver, simulator or measurement CLI.

## Frozen phases and matrix

| Layer | Warmup / pre / scan / post | Total | Scan fractions | Recovery window |
|---|---|---:|---|---:|
| SIM (both traces) | 10000 / 10000 / 10000 / 30000 | 60000 | 0, .10, .25, .50 | 1000 |
| DB (cluster052) | 2000 / 2000 / 2000 / 6000 | 12000 | 0, .25 | 200 |

SIM has 2 traces ×3 capacities ×4 fractions=24 descriptors; DB medium capacity has 2 fractions=2 descriptors. Ten CSV files contain 504,000 rows total, shared across capacities/policies/repeats; three normalized slices. Policy/repeat lists describe future replay, not completed runs. No generated request is added: scan positions are replaced, so total length and all warmup/pre/post requests remain fixed.

## Positions, keys and payloads

New local Random(20261127).shuffle(range(scan_length)) once per trace/layer, with identity seed derivation. Use first round(f*scan_length) permutation entries and apply sorted offsets. Nested fractions, no global RNG or Python hash(), no policy/cache-result input. Fingerprint permutation/selected offsets as compact ASCII JSON arrays without newline and SHA256, matching S0.1 golden fingerprints. SIM replacement counts 0/1000/2500/5000, DB 0/500. Source order outside those positions is preserved exactly.

Generated key `scan:<trace_id>-<layer>:20261127:<scan-offset>` is unique and disjoint from the normalized `real:<trace_id>:` namespace. Noncanonical input namespaces are rejected instead of silently renaming a collision. Every generated key occurs once. Workload CSV fields/ordering: seq,phase,key,size_bytes,is_scan,source_seq. seq contiguous; source_seq is normalized eligible-read seq (blank on generated keys), not the physical raw CSV row. Core size_bytes=1024 regardless of descriptive normalized sizes. CSV UTF-8/no BOM/LF/minimal quoting, deterministic header/field order; explicit phase order does not depend on dictionary insertion order.

`payload_for_key(key,size_bytes=1024)` repeats SHA256(UTF-8 key) digest bytes and truncates to exact length, identically for real/scan keys. This is synthetic immutable content for future simulator/PG, not recovered original values. Generated UTF-8 key-byte histograms are in manifest.workloads; resident cost is 1024+key bytes+64, ghost cost key bytes+32. No interned payload trick or SQL is used in S2.

## Budget and controls

W=sum(1024+UTF-8 normalized-key bytes+64) over distinct real keys in the full unmodified layer base slice. Cmax=max such cost, g=p/q=.10, K=16*Cmax. Nominal=floor(capacity_fraction*W), minimum=floor((K-1)*q/(q-p))+1, effective=max(nominal,minimum). Floor uses exact decimal rationals. Two-hit reserve=floor(B*g), resident=B-reserve; baseline/LFU get all B. Same effective B across every fraction/policy/repeat for a trace/layer/capacity; generated keys never affect W. Descriptor records all amounts/adjustment flag. Independent tests use a slow integer search and the real audit independently checks all seven budget cells. No minimum adjustment needed in the real matrix; unit cases cover it. No budget tuning from outcomes.

Companion scenario metadata maps each scenario ID to its same-capacity s00 control ID, base ID and control workload path. Matching trace/layer/base/phases/payload/seed/config/policies/load/B is verified; f=0 maps to itself. Use explicit mapping rather than parsing names. Future recovery compares the same policy/repeat block; no recovery is computed here.

## Descriptor and metadata layout

Frozen descriptor JSON Schema disallows extra properties. `data/scenarios.json` holds exact v2 descriptor objects returned by prepare. Source URLs/hashes/license/profile and normalized SHA are in `data/manifest.json`; its scenario_metadata links each descriptor to base and workload records containing phase boundaries, replacement count, key namespace, payload rule and source/base hashes. This is a storage clarification, not a changed scientific contract or added descriptor field. Acquisition dates, HTTP status/Range/ETag, code HEAD/dirty flag, source hashes and software versions are isolated in `data/acquisition.json`, and can differ between roots without changing scientific identity.

config_sha256 is SHA256 of parsed config serialized as sorted-key compact JSON, UTF-8, ensure_ascii=False, allow_nan=False and one final LF. It differs from the frozen raw config-file hash because whitespace is not scientific identity. All paths within manifests are relative to their stated data root. Historical acquisition metadata validates stable source identities (trace/URL/commit/length/hash); new download dates/methods/ETags may differ without replacing that history, which supports fresh clones with published manifests. Existing conflicting scientific bytes (CSV, normalized slice or scientific manifest) raise instead of overwriting; exact matches reuse, with publication via validated temp/fsync/atomic rename under per-target lock. The complete preparation is not a transaction: a later conflict may leave newly created earlier artifacts, but never replaces existing different bytes. Fix the cause or select a fresh output root.

Actual example, fully schema-validated, cluster052 medium SIM /25%:

```json
{
  "ablation_id": null,
  "actual_scan_fraction": 0.25,
  "base_working_set_bytes": 29332513,
  "budget_bytes": 1466625,
  "capacity_fraction": 0.05,
  "concurrency": 1,
  "config_sha256": "d1a845a230b03d0a0aabe73efcee16f814f70384eec4103b2bdf61f75aa5ff3a",
  "contract_version": 2,
  "ghost_fraction": 0.1,
  "ghost_reserve_bytes": 146662,
  "layer": "sim",
  "max_base_entry_cost_bytes": 1173,
  "minimum_budget_adjusted": false,
  "minimum_budget_bytes": 20853,
  "nominal_budget_bytes": 1466625,
  "offered_rps": null,
  "phase_lengths": {
    "post": 30000,
    "pre": 10000,
    "scan": 10000,
    "warmup": 10000
  },
  "policies": [
    "lru_all",
    "lru_twohit",
    "lfu_all"
  ],
  "profile": "core",
  "python_version": "3.12.5",
  "recovery_censor_limit": 30000,
  "recovery_consecutive_windows": 3,
  "recovery_threshold": 0.95,
  "recovery_window": 1000,
  "repeats": 5,
  "replacement_permutation_sha256": "3eeaa486c3cb8c3b88c317908db1e882ea7c2cda799311a0aaba56e141aabccb",
  "replacement_positions_sha256": "d51b2d70a06b9bf9ddb8be817905dda0ad29dc45b5945175706fa378978975e8",
  "resident_budget_twohit_bytes": 1319963,
  "rng_implementation": "CPython 3.12.5 random.Random.shuffle (MT19937)",
  "rng_seed_derivation": "identity: rng_seed = seed; reset local RNG for each trace/layer",
  "scan_fraction": 0.25,
  "scenario_id": "cluster052-sim-c05-s25",
  "schema_version": 2,
  "seed": 20261127,
  "trace_id": "cluster052",
  "workload_group_id": "cluster052-sim",
  "workload_path": "workloads/cluster052-sim-s25.csv",
  "workload_sha256": "8e0bac6f9ddf49bcb07cfa4fe512462b72abb4370e9e80c2cff097fd0b10e297"
}
```

## Commands actually exercised

```powershell
.\.venv\Scripts\python.exe scripts/prepare_data.py --data-dir data
.\.venv\Scripts\python.exe scripts/prepare_data.py --data-dir data --offline
.\.venv\Scripts\python.exe scripts/prepare_data.py --data-dir data/repro --offline
.\.venv\Scripts\python.exe scripts/verify_prepared_data.py --data-dir data --compare-dir data/repro
```

The second root was prepopulated by unit-tested acquire_prefix local imports of the two verified trace prefixes and two pinned source documents. The audit independently reconstructs normalized bytes from raw CSV and checks every real workload row/position/count/hash, budgets and all schema/control links. Reproduction compares 15 scientific files (3 normalized +10 workload +2 JSON manifests/index) byte-for-byte; acquisition/receipt metadata is deliberately separate. See S2_REPORT.md and docs/s2/real_validation.json. `python -m measure prepare/reproduce` remains planned for a later CLI stage and is not claimed implemented here.

Offline unit tests use small local files/mock HTTP and isolated generated test roots. Actual real-data acquisition/validation is an explicit script action, separate from default pytest. All test-only mocked data stays in pytest temporary directories, never the committed data manifests or results/. No official measurement, performance selection or S3 implementation.
