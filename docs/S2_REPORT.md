# S2 — verified real dataset pipeline and deterministic generator

Date: 2026-11-28, Asia/Saigon. Technical preparation evidence for Công; no independent QA/official benchmark or S3 work. Contract/schema v2 and scientific configuration unchanged.

## 1. Starting/final SHA and Git preflight

Starting `497954284e20c521311525876315fbba2621ab93`, branch feat/research-core, tracking origin/feat/research-core. Fetch succeeded; remote feature matched that SHA, local/remote main remained `70fa2f0452de932a786d9eeeb71fe71dceb4acbf`; worktree clean before S2 evidence/source changes. No user changes overwritten. Baseline full pytest ran before implementation: 267 passed in 17.48s, exit 0 (baseline.txt).

Final SHA is the commit introducing this report; resolve exactly with `git log -1 --format=%H -- docs/S2_REPORT.md`. Literal final local/remote SHA and post-push status are reported in the final handoff, because a commit cannot embed its own SHA.

## 2. Files created/changed

Added src/cachepol/{trace.py,workload.py,storage.py,contracts.py}, tests/{test_trace.py,test_workload.py}, scripts/{prepare_data.py,verify_prepared_data.py}, docs/WORKLOAD.md, this report, data/{manifest.json,scenarios.json,acquisition.json} and compact docs/s2 logs/validation/manifest/source hashes. Updated docs/DATASET.md, AI-LOG.md, requirements.in/requirements.lock and .gitignore (exclude second-root reproduction). Frozen scientific documents/config/schema, shared fixtures and S1 policy implementation/tests were not changed.

Raw/downloaded documents, normalized CSV, generated workload CSV and second-root files remain ignored local artifacts. No results/raw or performance output produced.

## 3. Trace interfaces

- acquire_prefix(source: Source, data_dir: Path, *, offline=False, local_path=None, client=None, retries=2) -> Path.
- verify_prefix(path,source) verifies exact length and SHA before parsing/import reuse.
- parse_prefix(path: Path, source: Source, *, retain_reads=60000) -> ParsedTrace, retaining bounded leading read records while strictly scanning every complete row in the verified prefix.
- base_profile(parsed,count), normalized_rows(parsed,count), write_normalized(parsed,count,target).

Source is a pinned ID/URL/byte length/hash record. Headerless 7-column strict UTF-8 CSV; GET/GETS only, source order and repeated keys preserved, stable real:<trace_id>:<original-key> identity. Unsupported operations counted, malformed interior aborts, unterminated final fragment dropped only after raw hash verification. No timestamp sorting. Canonical size uses first positive read-record size across the full verified prefix, otherwise flagged 1024; core payload fixed 1024. Writes/TTL do not affect workload. See DATASET.md for profile/statistic definitions.

Acquisition accepts validated local imports/cache or HTTP 206 exact range/identity encoding, also bounded HTTP 200 streaming. Timeouts/default three-attempt transport/5xx limit and deadline; hash mismatch/truncation/range mismatch fail. Temporary bytes validated before fsync/atomic rename under exclusive per-target pipeline lock; different existing bytes never overwritten. Local import is also rehashed during copy before publication. Existing receipt provenance must match the pinned source.

## 4. Workload preparation interface and schema organization

`cachepol.workload.prepare(config: dict, data_dir: Path, *, offline: bool=False) -> list[dict]` exactly preserved. Frozen config validated before I/O; runtime CPython 3.12.5 required. Dataset-only helper scripts are working; planned python -m measure CLI is not implemented.

Frozen closed descriptor schema unchanged. scenarios.json contains exact v2 descriptors, while manifest.json links provenance, source/base/workload hashes, phase boundaries, replacement counts, generated namespaces, payload rule and matched-control IDs by scenario ID. Acquisition/generation dates, original HTTP status/Range/ETag, actual code HEAD/dirty flag/source fingerprints and software versions reside separately in acquisition.json. This satisfies additional provenance/control requirements without adding disallowed descriptor fields. Config SHA uses sorted-key compact UTF-8 JSON with final LF, separately from the original config-file byte hash.

## 5. Actual raw prefix lengths and hashes

Pinned commit `1c503676d6972d4394a360e09162149a6c00f516`, exact official URLs in DATASET.md/data manifest. Expected==actual:

| Trace | Bytes | SHA256 |
|---|---:|---|
| cluster052 | 8388608 | `52428dc51aa1666949266b81dc2cab9504c3eeb68475b7e661ca735fa3a35392` |
| cluster017 | 8388608 | `5f7ee16e16c74330c243accd3a5d249b48376f1b0b767cd54c904a86c279d495` |

Pinned README (4727 B) and LICENSE (18657 B) actually accessed and hashed, CC BY 4.0 confirmed with source links in DATASET.md and source_reference.json. Files selected before any policy measurements; no fallback/synthetic source substituted. Thịnh's original local handoff files were not available; exact official sources downloaded instead.

## 6. Actual parsing statistics

| Prefix | Total row fragments | Valid complete rows | Malformed | GET | GETS | Eligible reads | Unique | Singleton | Read inversions | Dropped tail B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cluster017 | 227543 | 227542 | 0 | 226573 | 217 | 226790 | 41293 | 23811 | 3 | 7 |
| cluster052 | 193103 | 193102 | 0 | 173042 | 5381 | 178423 | 64825 | 39590 | 26 | 12 |

Other-operation counts: cluster017: {'add': 216, 'cas': 190, 'set': 346}; cluster052: {'add': 8398, 'cas': 4731, 'delete': 1523, 'set': 27}.

Repeat ratio=(read count-distinct)/read count, not cache hit rate. Prefix primary repeat ratio 0.6366780068; secondary 0.8179240707. Raw size p50/p95 primary 27/963 B, secondary 592/838 B. All-operation inversions separately 30/3; eligible-read inversions above. Detailed missing-size/fallback/distribution summaries in data/manifest.json, base profile sizes/span/traffic statistics in real_validation.json. These are dataset descriptors, not policy outcomes.

## 7. P0.2 expected versus actual

| Base | GET expected=actual | GETS expected=actual | Unique expected=actual | Singleton expected=actual | Inversions actual |
|---|---:|---:|---:|---:|---:|
| cluster052-60000 | 58097 | 1903 | 26026 | 16594 | 7 |
| cluster052-12000 | 11645 | 355 | 6396 | 4358 | 1 |
| cluster017-60000 | 59938 | 62 | 17549 | 11191 | 0 |

All supplied expected fields matched, including cluster052/60k inversion count 7. No expected values changed. Original order retained despite inversions.

## 8. Normalized base hashes

Canonical UTF-8/no BOM/LF CSV with explicit seq,ts_s,key,size_bytes header/order; minimal quoting, decimal timestamps without redundant zeros. Positive per-key canonical sizes disclosed above; workload payload is fixed separately.

- `cluster052-60000`: `1aea51d100141cb6d8751c091c4dad411d8e6169569a00a788765a6384c6cd4d`
- `cluster052-12000`: `216fc647cdbebd6991c6a50344f5498c0f6f04e1ac506c0eb94154edc4edce2f`
- `cluster017-60000`: `b2ea589a0431a1cb3a91b3b68ce8be914aeaef456904ad2e7e813d57b080ac08`

Independent verifier reconstructs all normalized rows directly from raw CSV and compares the complete serialized bytes, not just the production parser's own hash result.

## 9–10. Phases and actual replacement counts

SIM: warmup/pre/scan/post=10000/10000/10000/30000, total60000, recovery window1000. DB:2000/2000/2000/6000, total12000, window200. No recovery computed in S2.

SIM f=0/.10/.25/.50 replaces exactly0/1000/2500/5000 scan requests for each trace; DB f=0/.25 replaces0/500. Total request count unchanged. Local Random(20261127).shuffle(range(scan_length)) once per trace/layer, identity seed, nested prefixes, sorted application offsets, no global RNG or policy outcome input. Generated key uses scan:<trace>-<layer>:20261127:<scan-offset>, never capacity/policy/repeat. source_seq preserves normalized eligible-read index outside injections; blank for generated keys. All output payload sizes=1024; future bytes are deterministic repeated/truncated SHA256(key) digest.

## 11. Budget table (logical bytes)

| Trace/layer/capacity | Base W | Cmax | Nominal=effective B | Minimum B | Adjusted | Ghost reserve | Two-hit resident |
|---|---:|---:|---:|---:|---|---:|---:|
| cluster052/sim/0.01 | 29332513 | 1173 | 293325 | 20853 | False | 29332 | 263993 |
| cluster052/sim/0.05 | 29332513 | 1173 | 1466625 | 20853 | False | 146662 | 1319963 |
| cluster052/sim/0.1 | 29332513 | 1173 | 2933251 | 20853 | False | 293325 | 2639926 |
| cluster017/sim/0.01 | 19628592 | 1135 | 196285 | 20177 | False | 19628 | 176657 |
| cluster017/sim/0.05 | 19628592 | 1135 | 981429 | 20177 | False | 98142 | 883287 |
| cluster017/sim/0.1 | 19628592 | 1135 | 1962859 | 20177 | False | 196285 | 1766574 |
| cluster052/db/0.05 | 7209468 | 1172 | 360473 | 20835 | False | 36047 | 324426 |

W only distinct real normalized keys in original base slice with 1024+UTF-8 key bytes+64. Generated keys excluded. Nominal=floor(capacity*W), minimum=floor((16*Cmax-1)*q/(q-p))+1, effective=max(nominal,minimum), g=p/q=.10. Independent audit slow-searches smallest B satisfying B-floor(.10B)>=16*Cmax and checks the reserve. All policies use the same total B; no adjustment needed in real cells, unit tests cover adjusted budgets. Budget unchanged across fractions/repeats/policies.

## 12. Descriptor count

26 schema-valid descriptors:24 SIM (2×3×4),2 DB (cluster052/5%,0/25%). Ten deduplicated workload CSVs shared across capacities; no per-policy/repeat duplication. Each descriptor keeps full B/nominal/minimum/adjustment/partition, frozen versions, layer recovery settings, config/workload hashes and seed/RNG fingerprints.

## 13. Workload hashes and matched controls

| CSV | Requests | Scan fraction | Replacements | SHA256 |
|---|---:|---:|---:|---|
| cluster052-sim-s00.csv | 60000 | 0 | 0 | `158b924d93d289e85e669dcfdff7b835c126ce4240c8a3bd82ec9e13c03e148e` |
| cluster052-sim-s10.csv | 60000 | 0.1 | 1000 | `939b1c51d03c22c77c228da77e76abd03a3b3abf64aa1b65a6da1dcb51ba5ec6` |
| cluster052-sim-s25.csv | 60000 | 0.25 | 2500 | `8e0bac6f9ddf49bcb07cfa4fe512462b72abb4370e9e80c2cff097fd0b10e297` |
| cluster052-sim-s50.csv | 60000 | 0.5 | 5000 | `37fe2059c1131ad724ab33e1474af36e2a071cf354f1cb6417e7e14c3bf0464b` |
| cluster017-sim-s00.csv | 60000 | 0 | 0 | `e0628e176226445f6301b092b1aabcdb1cccf95a438e434bd6efe732396edf30` |
| cluster017-sim-s10.csv | 60000 | 0.1 | 1000 | `19a9da039abefb6bfe84684676e09fb62ae1103b028845e447b51f3c7391255a` |
| cluster017-sim-s25.csv | 60000 | 0.25 | 2500 | `cf2861059d069144c0be328b6853781a055786f67a707b9f8959c84c256fdf4c` |
| cluster017-sim-s50.csv | 60000 | 0.5 | 5000 | `c4084d2b2dcb1242d8eb32a84ba9376f855826defd1b433acddf48424464e286` |
| cluster052-db-s00.csv | 12000 | 0 | 0 | `07f94c38013d78037ecf9da18346c3eaf1d001dd42af8d8e4bc6d53187b1d0d9` |
| cluster052-db-s25.csv | 12000 | 0.25 | 500 | `d5e2e516ad1a733d1185f35fca39c81bb2cda41c824a3388ab2424876ca37d79` |

All26 scenario/control links verified for same trace/layer/base/phases/B/payload/seed/config/policy lists/load and same unchanged pre/post sequence; only scan fraction differs. f=0 controls self-link. Mapping is in manifest.scenario_metadata and real_validation.matched_controls. Every real workload row/position/count/key/size/hash checked independently against raw input. Generated keys unique, singleton and disjoint; generated UTF-8 key-length histograms are in manifest.workloads and are checked against actual CSV keys.

## 14. Unit/full pytest and commands

Baseline267 passed in17.48s (exit0). Initial new tests56 passed in11.22s (exit0). Time-span regression failed1 before fix, passed1 after; short-prefix regression failed2/passed2 before fix, passed4 after. Intermediate full324 passed in21.74s. An intermediate complete suite had 328 passed in21.66s. A fresh-clone acquisition regression then failed1 before fix and passed1 afterward. After all final source/coverage changes, **329 passed in30.25s**, no failures/errors/skips:34 trace tests,28 workload tests,114 policy unit,150 differential,3 development smoke. All267 S1 tests retained unmodified. Default pytest uses no dataset network calls; mocked prepare data is isolated in pytest temp roots and never used as real evidence.

Exact argv/output/status retained in docs/s2/commands.json and text/JUnit logs. Commands actually exercised:

```text
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m pytest tests/test_trace.py tests/test_workload.py -q --junitxml=docs/s2/new_tests.xml
.venv/Scripts/python.exe -m pytest -q --junitxml=docs/s2/final.xml -o junit_family=xunit1
.venv/Scripts/python.exe scripts/prepare_data.py --data-dir data
.venv/Scripts/python.exe scripts/prepare_data.py --data-dir data --offline
.venv/Scripts/python.exe scripts/prepare_data.py --data-dir data/repro --offline
.venv/Scripts/python.exe scripts/verify_prepared_data.py --data-dir data --compare-dir data/repro
.venv/Scripts/python.exe -m pip install -e . --no-deps --no-build-isolation
.venv/Scripts/python.exe -m pip check
```

These commands ended0; explicit pre-fix regression commands (including the archived-acquisition case) ended1 and their failure logs are retained. Initial online acquisition/helper calls and local import operations were actually executed before offline reproduction; source HTTP/cache receipts describe their actual methods. Dependency addition installed successfully in existing venv (install.txt); editable package metadata was refreshed to include jsonschema, no global installs. The real second-root CLI also succeeded with --offline --import-prefix cluster052=data/raw/cluster052.prefix --import-prefix cluster017=data/raw/cluster017.prefix. pip check reported no broken requirements. Corrected scope/publication review exited0: eight frozen artifacts and all S1 policy/tests unchanged,42 existing dependency pins preserved; five new pins are attrs26.1.0,jsonschema4.26.0,jsonschema-specifications2025.9.1,referencing0.37.0,rpds-py2026.9.1. Initial review-only glob included ignored bytecode absent from the baseline commit and exited1; fixed by enumerating tracked Git test files, without source changes. Console evidence copies use LF; one trailing traceback-formatting space triggered staged whitespace check exit1 and was removed without changing failure/assertion content. Staged diff/hash and live push status follow report writing.

## 15. Independent properties

Tests/audit compute expected counts without using production calculations: integer/Decimal replacement counts, one-time generated-key frequency, exact original request identity outside positions, Counter-based real working set excluding injections, and slow integer-search minimum B. All actual descriptors validated using unchanged Draft2020-12 schema. Canonical config hash is independently recomputed and checked. Existing byte differences reject instead of overwriting, exact reuse is idempotent, bad runtime/config fails before I/O. Network mocks cover Range/200 bounds, encoding/length/hash mismatch, server/transport retries and cleanup; parser cases cover order/repeated keys/malformed interior/tail/empty/encoding/insufficient input.

## 16. Reproducibility

Actual second root data/repro populated using checksum-validated imports of both raw prefixes and both source documents. Both roots regenerated under final code offline and independently checked. 15 scientific files are byte-identical:3 normalized CSVs,10 workload CSVs,manifest.json andscenarios.json; every deterministic descriptor identical. No absolute local root persisted. Operational acquisition receipts/date/method/code-first-adoption metadata is separate and intentionally not part of scientific byte identity. Repeated same-root generation also preserved all bytes in unit tests and actual offline regeneration succeeded.

## 17. Actual defects and fixes

1. Descriptive time span was last-first, yielding-4 for source times5,1. A real failing regression (expected4) was retained; use max-min in prefix/base profiles, keep event order unchanged. Actual pinned profiles/hashes unaffected.
2. Fixed65536 iterator chunk size consumed another chunk for a4-byte requested test prefix. Two tests exposed pulls=2; bound chunk size by requested prefix. Four range/status/boundary tests passed afterward. The real8MiB prefix is a65536 multiple and was already correct.

3. Historical acquisition receipts were compared in full, incorrectly rejecting fresh-clone downloads with different operational dates/methods despite identical pinned bytes. A failing regression was retained; validate stable trace/URL/commit/length/hash identity for both archived and current receipts while preserving historical metadata. Incorrect source identity remains rejected.

Local import copied bytes were additionally rehashed before atomic publication after review, and receipt/runtime checks strengthened. A malformed multi-file patch was rejected before mutation and correctly reapplied; it was an editing failure, not a hidden data/test PASS. No P0.2 mismatch or favorable-scenario selection occurred.

## 18. Download/storage usage

Exact retained trace bytes:16,777,216 total (2×8MiB). Small pinned documents23,384 B plus receipts. Primary raw/cache folder16803248 B, normalized6309603 B, workloads29881643 B; total primary logical file lengths53058187 B, excluding second root. Second root53056027 B. These are actual file lengths, not allocated filesystem blocks or total TLS/network overhead. Metadata/source probes were additional small requests; no full trace/archive downloaded. No temporary files or large generated/raw data staged.

## 19. AI-LOG changes

Recorded actual verified source/license reading, real acquisition/parity, dependency addition, schema-compatible companion metadata choice, independent properties/reproduction, actual failing regressions and fixes, and limits of precommit dirty provenance. No invented AI mistakes, independent QA, official result or S3 credit.

## 20. Commit/push

Commit after relevant checks with `feat: implement verified trace ingestion and deterministic workloads`, push origin/feat/research-core, no force/no main merge. Final response supplies actual new SHA, push/remote comparison, tracking and clean worktree after this report is committed. Main is expected to remain70fa2f0452de932a786d9eeeb71fe71dceb4acbf and is checked live at final handoff. No commit of .venv, raw prefixes, normalized/workload CSV, second root, secrets or fake results. Contracts/config/fixtures/S1 policy bytes checked against the starting state before publication.

## 21–22. Limitations/blockers and verdict

Blockers:none for S2 acceptance. Scope is two short derived read-only windows, fixed synthetic payloads and controlled one-time scan replacement, not a complete production replay. Missing-positive sizes require disclosed offline canonical fallback; no production hit/TTL/write outcomes replayed. Linux execution not run; serialization is explicitly portable LF/UTF-8 and verified across two Windows roots. A killed publisher can leave a lock needing inspection; preparation is per-file immutable, not a whole-directory transaction. Acquisition metadata preserves first-adoption precommit dirty/code fingerprints rather than pretending to be an S7 clean candidate; final scientific bytes were reverified under final source hashes in test_summary.json. Fresh-clone acquisition needs network or the documented complete cache (two traces plus two metadata documents). No benchmark or cache-policy selection used this data.

**S2 verdict: PASS.** Stop after dataset/workload preparation. No simulator, PostgreSQL HTTP service, driver, evaluation pipeline/full reproduction CLI, official benchmark, research-question change or S3 work.
