# Verified Twitter dataset — S2

Checked from the pinned source on 2026-11-28 (Asia/Saigon). Attribution: Twitter cache-trace contributors; access patterns derived from anonymized Twitter cache traces. The [pinned README](https://raw.githubusercontent.com/twitter/cache-trace/1c503676d6972d4394a360e09162149a6c00f516/README.md) states CC BY 4.0 for data/documentation; the [pinned LICENSE](https://raw.githubusercontent.com/twitter/cache-trace/1c503676d6972d4394a360e09162149a6c00f516/LICENSE) identifies Attribution 4.0 International ([license URI](https://creativecommons.org/licenses/by/4.0/)). Their actual byte hashes and HTTP status are recorded in docs/s2/source_reference.json; preparation independently verifies the pinned document bytes. No entire production archive was downloaded.

Commit: `1c503676d6972d4394a360e09162149a6c00f516`. Exact trace URL prefix: `https://raw.githubusercontent.com/twitter/cache-trace/1c503676d6972d4394a360e09162149a6c00f516/samples/2020Mar/` plus the filename below. Each verified raw file is bytes 0–8388607 inclusive, exactly 8,388,608 bytes; hashes include any unterminated tail.

| Role / filename | Actual bytes | Actual SHA256 |
|---|---:|---|
| Primary SIM/DB / cluster052 | 8388608 | `52428dc51aa1666949266b81dc2cab9504c3eeb68475b7e661ca735fa3a35392` |
| Secondary SIM / cluster017 | 8388608 | `5f7ee16e16c74330c243accd3a5d249b48376f1b0b767cd54c904a86c279d495` |

## Acquisition and strict parsing

`trace.acquire_prefix(source, data_dir, *, offline=False, local_path=None, client=None, retries=2)` validates an exact-size cache/import, or requests HTTP Range with identity encoding. HTTP 206 must have matching Content-Range and consistent Content-Length; HTTP 200 is streamed and closed at the prefix boundary. Transport/5xx errors have bounded retries (default three attempts total), connect/read timeouts and a 120-second chunk-loop deadline (an in-flight read can add at most its timeout). Nonmatching hashes, lengths, ranges or encoding are errors. No hash updates or alternate clusters are accepted. Copy/download temporary bytes are hashed before publication, flushed/fsynced and atomically renamed under an exclusive per-target lock. Different existing bytes are rejected; matching bytes are reused. This lock coordinates pipeline writers, not arbitrary external filesystem modifications. A process killed during publication may require inspection of its stale lock; no unrelated lock is automatically deleted.

`trace.parse_prefix(path, source, *, retain_reads=60000)` verifies the entire raw byte length/hash before decoding. It scans all complete physical records, even after retained base reads are collected. Headerless strict UTF-8 seven-column CSV: timestamp,key,key_size,value_size,client_id,operation,ttl. Keep get/gets case-insensitively; unsupported non-read operations are counted separately from malformed data. Any malformed complete interior row aborts with row number/statistics, including invalid encoding or numeric columns. An unterminated final prefix fragment is conservatively dropped even if its partial fields look valid; its byte count and flag are recorded. No sort, request deduplication, whitespace stripping or splitting of keys. Prefix key with `real:<trace_id>:` only, preserving original identity one-to-one. Source row ordinals are retained internally; normalized seq is contiguous eligible-read order.

Canonical size per key is first positive GET/GETS value_size anywhere in the verified 8 MiB prefix, otherwise 1024 with a fallback flag. Writes never provide size/frequency input. This is disclosed offline descriptive normalization, not online prediction; all core workload requests instead use fixed 1024 bytes. Raw missing sizes and fallback-key counts are distinct statistics. Neither trace production hit/miss outcomes nor writes/TTL are replayed. Reported time span is max timestamp minus min timestamp while request order remains unchanged.

## Actual prefix statistics

Total row fragments includes one dropped tail; valid rows excludes it. Inversions here concern adjacent eligible reads; all-operation inversions are separately recorded in the manifest.

| Trace | Row fragments / valid | GET / GETS | Other operations | Unique / singleton keys | Tail bytes | Read inversions |
|---|---:|---:|---:|---:|---:|---:|
| cluster052 | 193103 / 193102 | 173042 / 5381 | 14679 | 64825 / 39590 | 12 | 26 |
| cluster017 | 227543 / 227542 | 226573 / 217 | 752 | 41293 / 23811 | 7 | 3 |

Every complete row validated; malformed interior rows=0 for both prefixes. Detailed operation counts, raw value-size nearest-rank p50/p95, missing sizes, repeat fractions and source-order inversions: data/manifest.json, datasets.<trace>.statistics.

## P0.2 parity and canonical slices

Independent script reconstructs GET/GETS order directly from verified bytes, checks the supplied P0.2 counts and serializes normalized CSV independently. All supplied expected values matched; expected values were not changed.

| Base | GET / GETS | Unique / singleton keys | Inversions | Span (s) | Raw value-size p50/p95 |
|---|---:|---:|---:|---:|---:|
| cluster052-60000 | 58097 / 1903 | 26026 / 16594 | 7 | 4.0 | 27 / 943 |
| cluster052-12000 | 11645 / 355 | 6396 / 4358 | 1 | 1.0 | 27 / 920 |
| cluster017-60000 | 59938 / 62 | 17549 / 11191 | 0 | 83.0 | 591 / 835 |

Normalized CSV is UTF-8 without BOM, LF, header `seq,ts_s,key,size_bytes`, minimal CSV quoting, canonical non-exponent decimal timestamps without redundant fractional zeros, exact key strings, positive canonical size. No platform newline translation.

- `normalized/cluster052-60000.csv` SHA256 `1aea51d100141cb6d8751c091c4dad411d8e6169569a00a788765a6384c6cd4d`
- `normalized/cluster052-12000.csv` SHA256 `216fc647cdbebd6991c6a50344f5498c0f6f04e1ac506c0eb94154edc4edce2f`
- `normalized/cluster017-60000.csv` SHA256 `b2ea589a0431a1cb3a91b3b68ce8be914aeaef456904ad2e7e813d57b080ac08`

## Re-acquire or import

From repository root after installing requirements.lock and editable package:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_data.py --data-dir data
.\.venv\Scripts\python.exe scripts/prepare_data.py --data-dir data --offline
.\.venv\Scripts\python.exe scripts/prepare_data.py --data-dir data --import-prefix cluster052=path/to/cluster052.prefix --import-prefix cluster017=path/to/cluster017.prefix
```

The first two commands were actually run. The import switches call the separately unit-tested exact-prefix importer; the actual second-directory reproduction used imports of all four pinned trace/document files via acquire_prefix. Offline requires both trace prefixes and both small source documents plus valid receipts in the selected root's raw/ cache. It never silently contacts the network. No shared Thịnh filesystem path was available or assumed. Sources were chosen before policy runs; both are eligible, so no source substitution or performance-based selection occurred.

Raw/normalized/workload files are ignored by Git; compact manifests and verification evidence are committed. Data manifest organization preserves the contract's information across linked records: source/profiles in manifest.datasets, normalized hashes in manifest.bases, descriptor fields in scenarios.json, and actual acquisition dates/code/environment in acquisition.json. Operational acquisition/generation metadata is separate from deterministic scientific identity. First-adoption metadata honestly records a dirty S2 working tree and source-file hashes; it is not an S7 clean candidate or official measurement manifest. Reuse preserves that history while regenerating and checking scientific bytes. Fresh local receipt dates/methods may differ; stable source URL/commit/byte-count/hash must still match both current cache and archived provenance.

Limitations: two short read-only derived prefixes, primary 60k spans only 4 seconds and secondary 83 seconds. Fixed payload/dummy content and controlled synthetic scan replace production values/traffic semantics. These statistics verify dataset preparation, not caching performance, SQL counts or production generalizability. Windows was actually exercised; LF/UTF-8 serialization and two-directory byte tests support portability, but Linux execution is not claimed.
