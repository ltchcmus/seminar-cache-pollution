# Cache engine — frozen contract v2 implementation

`src/cachepol/policies.py` implements only the shared, in-process cache engine. It imports Python standard-library modules only; no trace parser, simulator, DB, HTTP, workload generator or measurement CLI. Contract/schema v2 and scientific configuration are unchanged. The optional `no_cache` extension is not implemented; its name is rejected rather than returning a stub.

## Interface and lifecycle

```python
create_policy(name: str, budget_bytes: int, ghost_fraction: float = 0.10) -> Policy
policy.lookup(key: str) -> Lookup
policy.complete_miss(key: str, value: bytes) -> InsertResult
policy.snapshot() -> dict
```

Lookup is an immutable record `{hit, value}` (miss value=None); InsertResult is immutable `{admitted, evictions, evicted_bytes}` with resident eviction counts/bytes for this completion only. A zero-length bytes value is still a hit. Each factory call creates independent state. Reject unknown names, non-integer/bool/nonpositive budgets, and non-real/bool/nonfinite/out-of-range ghost fractions for all policies. Validation is TypeError for invalid argument types and ValueError for invalid names/ranges. Keys must be strings; payloads immutable bytes. Invalid operation argument types do not change state. Unsupported UTF-8 strings cannot be assigned a resident cost.

Core g=0.10. Other valid fractions are available for explicitly labeled ablations; the policy factory cannot infer the experiment profile, so the caller/descriptor must provide that label. Partition arithmetic uses Fraction(str(g)) and integer floors, avoiding binary-float rounding of the declared decimal fraction even for large B. No core generator minimum adjustment is applied inside this direct policy factory; fixture budgets stay exact.

The caller issues lookup, fetches origin bytes for each miss, and calls complete_miss exactly once on each successful origin response. An origin error has no completion and no rejection. No request-token or per-key historical registry is used to enforce the caller's responsibility. This engine does not coalesce concurrent misses.

All state is single-threaded. A future service must lock each lookup, completion and snapshot, release the lock while doing DB I/O, then reacquire it for completion. The GIL is not a substitute for that operation-level lock. Concurrent completion order determines state; serial replay remains the research core. Concurrent execution itself has not been integrated or benchmarked in S1.

## Algorithms and structures

| Policy | Resident structure | Admission | Eviction and hit behavior |
|---|---|---|---|
| lru_all | OrderedDict key→immutable-payload entry | Every fitting new completed miss | Oldest entry; hit/duplicate moves key to MRU |
| lru_twohit | Same resident LRU plus bounded OrderedDict key→logical ghost cost | First completed miss keeps marker only; next completed miss while marker survives admits payload | Resident LRU; ghost oldest marker evicted for capacity; resident hit never changes ghost |
| lfu_all | Resident map plus doubly linked, strictly increasing frequency buckets; each nonempty bucket has OrderedDict keys in last-access order | Every fitting new completed miss, frequency=1 | Head bucket is minimum frequency, oldest key within it is victim; actual hit moves key to f+1 bucket |

LFU hits use the current bucket's next pointer: reuse f+1 if present, otherwise insert that adjacent bucket. Remove empty buckets immediately. Insert at frequency 1, even if that key was resident previously. Duplicate completion only moves within the current bucket's recency order; it does not increase frequency. Resident eviction removes both the entry and its bucket membership. No global frequency history, aging, heap or stale heap entries.

Two-hit completion order: already resident → oversized resident → ghost hit/remove/admit → oversized ghost → first-touch marker/reject. Resident eviction does not populate ghost. Ghost expiry is bounded LRU capacity, not TTL. A ghost removal for admission does not count as eviction. Oversized paths bypass without evicting resident objects or changing ghost state. Make room before inserting, so partition bounds also hold at intermediate mutations. Ghost contains key/cost only, never payload. With adequate space, a,a,a gives MISS,MISS,HIT; the second request is still an origin read.

## Logical memory and counters

Resident entry cost=len(payload)+len(key.encode('utf-8'))+64; ghost cost=len(key.encode('utf-8'))+32. Total logical budget B, two-hit ghost=floor(B*g), resident=B-ghost; admit-all policies use all B and no ghost. Unused reserve is never borrowed by resident. Scalar byte counters change by insertion/removal deltas; the hot path never recomputes a sum over state. Peak logical bytes is a cumulative scalar maximum updated at memory mutations, including intermediate states. Logical memory is a research model; actual Python allocations, allocator retention and process RSS are different and not measured by these counters.

| Snapshot fields | Semantics |
|---|---|
| requests, hits, misses | lookup only; requests=hits+misses |
| completed_misses | Each successful caller completion, including duplicates; never another request |
| admissions | New resident insertions only |
| duplicate_completions | Key already resident at completion; admitted=true, zero evictions, no replacement of existing bytes, admission or LFU-frequency increase |
| admission_rejects | Sum of first_touch, oversized_resident, oversized_ghost reason counters, exactly one per declined completion |
| evictions, evicted_bytes | Resident capacity removals and full logical resident entry costs |
| ghost_evictions, ghost_evicted_bytes | Ghost capacity removals and full logical ghost costs; admission removal excluded |
| resident_bytes, ghost_bytes, peak_logical_bytes | Current logical totals and global high-water mark, always within partitions/total B |
| unused_ghost_reserve_bytes | Ghost partition minus occupied ghost bytes; zero for admit-all |
| resident_keys, ghost_keys | Detached unique string lists, sorted by Python string ordering; no recency order or mutable internal references |

completed_misses=admissions+admission_rejects+duplicate_completions. Resident and ghost sets are disjoint. Snapshot is a pure JSON-serializable copy, does not mutate recency/frequency/counters, and exactly matches the frozen snapshot field set. Use snapshots at phase boundaries; future replay code must track its phase-local peak starting at opening state and through byte mutations, never subtract global peak snapshots. S1 does not implement phase replay or evaluation.

## Complexity and bounds

Let R/G be current resident/ghost key counts, e/g the resident/ghost evictions required by an insertion, and L the UTF-8 key length. With average-case hash operations:

- Lookup miss/hit and LFU bucket changes take O(1) structural work; string hashing/comparisons can additionally depend on key length. No full-cache traversal.
- Completion takes O(L+e+g) structural/accounting work, including UTF-8 encoding and multiple evictions. It is **not** worst-case O(1); one large item may evict many entries. Existing-resident duplicate still encodes the key but does not copy/replace payload.
- Snapshot copies/sorts key lists: O(R log R+G log G) key comparisons and O(R+G) output space, with string comparison costs dependent on keys.
- Storage is O(R+G) per-key entries/memberships plus resident payload bytes; LFU has at most R nonempty frequency buckets and one membership per resident. No structures grow with the number of previously evicted keys. Exact frequency/cumulative counter integers can increase in magnitude (bit length grows), as required by the no-aging semantics; logical modeled metadata remains the approved approximation.
- At least 64 bytes modeled per resident and 32 per ghost bound counts by their partitions even for empty keys/values. Python RSS has additional overhead, so this is not a process-memory guarantee.

## Mechanism and limitations

Two-hit can preserve reused resident objects during one-time scans because first touches consume only bounded key markers. It pays a second miss before admission, a smaller resident partition and potential ghost churn: reuse after marker eviction remains first touch. Which trade-off wins is a research measurement question; S1 supplies no empirical recommendation or PostgreSQL latency claim.

In the aabbaabb preflight, ASCII key/payload 1024 yields resident cost 1089. At B=2200, admit-all holds two entries (2178), giving two misses/six hits. Two-hit reserves 220, leaves 1980, holds only one resident, and incurs eight misses/zero hits. On resident eviction the key is not retained in ghost, so this alternating pattern repeats the two misses. Tiny direct fixtures intentionally bypass the future generator's 16-entry minimum. These are correctness examples, not official performance results.

This algorithm is neither TinyLFU nor S3-FIFO. TinyLFU estimates recent access frequencies to compare an incoming candidate against an eviction candidate; our policy uses a bounded exact key-marker test and resident LRU, without such a frequency estimator. [TinyLFU original paper abstract](https://arxiv.org/abs/1512.00727), checked 2026-11-27. S3-FIFO uses three static FIFO queues and a small FIFO filter; our resident eviction remains LRU and its first miss retains no payload. [S3-FIFO authors' abstract](https://pdl.cmu.edu/PDL-FTP/Storage/FIFOqueues-SOSP23_abs.shtml), checked 2026-11-27. No replication or transferred performance result is claimed.

## Validation

tests/test_policies.py covers original fixture per-request vectors/phase counts/state, aabbaabb, all rejection classes, ghost eviction, duplicates and LFU tie/reset behavior, UTF-8 costs, empty/variable payloads, exact boundaries, multiple evictions, validation, isolation and snapshot purity. Mapping guards reject iteration/items/values/keys scans during 2,000 requests per policy. Tests inspect that frequency buckets are nonempty, sorted, correctly linked, bounded by residents, and contain exactly the resident keys.

tests/reference_policy.py is independently written: plain resident dictionaries with access timestamps, list ghosts, min victim selection and recomputed logical bytes. It imports no production policies or cost/admission helpers. Differential tests compare Lookup/value, InsertResult, all snapshot fields and internal boundedness after lookups and each completion, including modeled origin errors and outstanding duplicate misses. Ten seeds 0–9, five budget/fraction pairs, 1,000 operations per case, three policies: 150,000 generated operations plus additional duplicate lookups/completions. The 4096/g=.25 pair is explicitly a test ablation, not a core scenario change.

tests/test_policy_smoke.py replays 100,000 synthetic accesses per policy with periodic development invariant/metadata checks. Timing includes those test checks, is machine-specific and is not an official policy benchmark. Exact test counts, operation/call counts, smoke records and limitations are in S1_REPORT.md and docs/s1 evidence.
