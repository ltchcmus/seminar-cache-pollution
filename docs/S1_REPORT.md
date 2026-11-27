# S1 — cache engine implementation report

Scope: cache engine only, developer verification for Công. Contract/config version 2 remains unchanged. No independent Hậu QA, dataset processing, DB/HTTP integration, official measurement or S2 work.

## 1. Starting and final SHA

Starting SHA: `70fa2f0452de932a786d9eeeb71fe71dceb4acbf`, branch feat/research-core. Preflight found clean worktree, identical local/remote feature SHA and main SHA; freeze commit `de783f424ad77dca3011681bfb50f34b661ed413` is an ancestor. No prior work overwritten.

Final SHA is the commit introducing this report, exactly resolvable with `git log -1 --format=%H -- docs/S1_REPORT.md`; the final handoff records its literal SHA and live remote comparison. A commit cannot contain its own literal SHA. Intended commit message: `feat: implement bounded cache admission and eviction policies`.

## 2–4. Implementation, files and interfaces

Added src/cachepol/policies.py with lru_all, lru_twohit and lfu_all. Standard library only, no side effects on import, no DB/HTTP/parser/CLI dependency. Public methods/signatures preserved:

```python
create_policy(name: str, budget_bytes: int, ghost_fraction: float = 0.10) -> Policy
lookup(key: str) -> Lookup
complete_miss(key: str, value: bytes) -> InsertResult
snapshot() -> dict
```

Lookup(hit,value) and InsertResult(admitted,evictions,evicted_bytes) are frozen dataclasses. Snapshot exactly matches frozen v2 fields, pure detached JSON data, sorted unique key lists. Factory validates names, positive integer budget (reject bool), finite 0<g<1 for all policies; each instance independent. Nondefault fraction exercised only as an explicit test ablation, core scenarios untouched. Optional no_cache is not implemented and is rejected.

Source/tests/docs added: src/cachepol/policies.py; tests/reference_policy.py; tests/policy_checks.py; tests/test_policies.py; tests/test_policy_differential.py; tests/test_policy_smoke.py; docs/POLICIES.md; this report. Updated AI-LOG.md. Added docs/s1/{commands.json,focused.txt,focused.xml,full.txt,full.xml,verification.json,manifest.json} as development-only evidence. No shared fixture expected value or scientific artifact was changed.

LRU uses OrderedDict for residents and bounded ghost; first completed two-hit miss records only marker, second miss admits if marker survives. Resident eviction never creates ghost. Existing-resident duplicate returns admitted true/zero eviction, preserves payload and memory, touches recency without admission/frequency increment. Oversized bypasses do not evict residents or mutate ghost. LFU has a linked increasing sequence of nonempty frequency buckets, bucket keys ordered by last access; actual hit moves to f+1, duplicate only reorders within f, reinsertion starts at 1, eviction removes all metadata for the resident.

## 5. Complexity

Average hash-structure lookup/hit/bucket update O(1), with key hashing/comparison costs dependent on key length. Completion O(L+e+g) for UTF-8 key bytes and required resident/ghost evictions. No claim of worst-case O(1) insertion. Snapshot O(R log R+G log G) key comparisons plus string comparison costs, O(R+G) detached output. Storage O(R+G) per-key metadata plus resident payloads; LFU buckets <=R. Exact frequency/counter integers grow in magnitude, but there is no key history or stale heap. Logical metadata approximation is not actual Python RSS. Full explanation: POLICIES.md.

## 6–7. Fixture parity

| Fixture/policy | Total misses | Hits | Misses excluding warmup | Admissions | Rejects | Resident evictions |
|---|---:|---:|---:|---:|---:|---:|
| Original B=2500 / lru_all | 6 | 4 | 5 | 6 | 0 | 4 |
| Original B=2500 / lru_twohit | 6 | 4 | 4 | 2 | 4 | 0 |
| aabbaabb B=2200 / lru_all | 2 | 6 | N/A | 2 | 0 | 0 |
| aabbaabb B=2200 / lru_twohit | 8 | 0 | N/A | 4 | 4 | 3 |

Tests compare every lookup/value and completion, per-phase original counts, full snapshot fields/memory/counters against independent reference state, expected full original vectors, final ordering and evictions. Fixture SHA256 inventory checked. Direct factory budgets stay 2500/2200 with no generator minimum adjustment. These are logical correctness fixtures, not actual PostgreSQL SELECT measurements.

## 8–9. Test execution and differential evidence

Initial focused run: **263 passed in 19.98 s** (113 unit +150 differential). Coverage review then added one explicit high-frequency LFU reset test and three smoke cases. Final complete pytest suite: **267 passed in 18.18 s**, comprising 114 unit, 150 differential and 3 smoke; zero failure/error/skip. JUnit and complete console output retained. Timings are actual development suite wall durations, not research results.

Differential seeds: **0,1,2,3,4,5,6,7,8,9**. Each seed/policy is tested at five (budget,g) pairs: (96,.10), (220,.10), (512,.10), (2200,.10), (4096,.25). Each case has 1000 generated operations: **150,000 operations**, **165,870 lookup calls**, **138,120 completion calls**, including outstanding duplicate lookups and modeled failed origins with no completion. Key lengths include empty, ASCII, long keys, Japanese, Vietnamese and emoji; immutable per-key payload sizes range from 0 to 4096 plus unique scan values. Comparison after every lookup and every successful completion; all v2 snapshot fields match. Every iteration checks counter/partition/disjointness invariants and bounded LFU membership/linkage. No oracle mismatch found.

The independent reference uses plain dict resident rows with timestamps/frequency, plain list ghosts, min-victim scans, recomputed byte sums and Decimal partition arithmetic. No production classes, cost helpers, bucket structure or admission helper is reused. It is a deliberately slow, test-only implementation; not research evidence or the production simulator.

## 10. Memory and counter evidence

All states satisfy requests=hits+misses and completed_misses=admissions+rejects+duplicates; each rejection has exactly one reason. Resident/ghost logical byte sums recomputed from actual stored entries in the tests, resident+ghost disjoint, each partition respected, global peak between current bytes and B. Ghost removal on admission does not count as eviction; evicted_bytes includes logical overhead and UTF-8 key bytes. DB-error modeling adds only lookup miss counters.

LFU bucket traversal checks strictly increasing frequencies, correct bidirectional links, nonempty buckets, exactly one membership for every resident, bucket count<=resident count and no evicted-key metadata. Every byte mutation has O(1) scalar production bound checks. Separate mapping guards reject whole-mapping iteration/items/values/keys in the hot path for 2000 accesses per policy. Snapshot is intentionally excluded from that no-scan guarantee because it copies/sorts keys at boundaries.

## 11. Development performance smoke

Each policy completed **100,000 generated accesses**; **300,000 total**. B=65536, payload 64 bytes, repeated hot keys mixed with unique scan keys. Periodic test checks every 1000 accesses plus final checks. No performance threshold or cross-policy scientific comparison is asserted.

| Policy | Elapsed seconds including test checks | Sampled maximum resident keys | Sampled maximum ghost keys | Sampled maximum LFU buckets |
|---|---:|---:|---:|---:|
| lru_all | 0.4067134 | 482 | 0 | 0 |
| lru_twohit | 0.3714324 | 32 | 163 | 0 |
| lfu_all | 0.4808681 | 482 | 0 | 4 |

These are development-only smoke observations from this host. Sampled maxima are labeled as samples; structural tests and bounded data structures establish per-key metadata bounds. RSS/CPU/HTTP/PG latencies were not measured and no production recommendation follows from the smoke times.

## 12–13. Actual bugs and AI-LOG

No production algorithm defect, test failure or oracle discrepancy was found in the recorded runs; no invented bug/fix is reported. Actual coverage improvement: the initial reinsertion case involved a key with old frequency 1; added a separate case evicting a key at frequency 11 and checking reinsertion at frequency 1. Full suite passed afterward. AI-LOG records implementation, independent verification, this actual coverage change and limited primary-source reading for TinyLFU/S3-FIFO distinctions. No fictitious rejected AI output or independent reviewer credit.

## 14. Commands, commit and push

From project root, V abbreviates `.venv/Scripts/python.exe`; exact commands/output/exit codes retained in docs/s1/commands.json.

| Command | Exit / evidence |
|---|---|
| git status --short / git branch -vv / git log -3 --oneline | 0, clean expected feature branch at preflight |
| git ls-remote origin refs/heads/main refs/heads/feat/research-core | 0, both starting refs 70fa2f0 |
| git merge-base --is-ancestor de783f424ad77dca3011681bfb50f34b661ed413 HEAD | 0 |
| V -m pytest tests/test_policies.py tests/test_policy_differential.py -q --junitxml=docs/s1/focused.xml -o junit_family=xunit1 | 0, 263 passed before additional coverage |
| V -m pytest -q --junitxml=docs/s1/full.xml -o junit_family=xunit1 | 0, final 267 passed |
| V -m pip check | 0, no broken requirements |
| V docs/s0/verify_fixtures.py | 0, independent original/counterexample/hash verification |
| Frozen-artifact/fixture/dependency byte checks and AST import review | 0, eight frozen artifacts and all fixture bytes unchanged, production imports stdlib only |
| Candidate secret/path review | 0, 61 files at initial scan, no pattern findings; subsequently added hash-only manifest reviewed separately |
| git diff --check | 0 |
| Staged whitespace/bytes, commit and push | Recorded in final console handoff, performed after this report is written |

Commit after relevant checks only, then push origin/feat/research-core without force. Final handoff verifies local SHA=remote feature SHA, clean worktree and main remaining at 70fa2f0452de932a786d9eeeb71fe71dceb4acbf. No main merge. Live push verification is necessarily performed after the commit containing this report; literal final SHA/push status is in that final handoff rather than invented before commit.

## 15–16. Limitations, blockers and verdict

Blockers: none identified in S1 acceptance checks. Exact logical budgets/metadata approximations are not Python RSS guarantees. Hash operations have average-case complexity and integer magnitudes grow with usage. Policy methods require external synchronization and exactly-once caller discipline; no runtime request-history validation, singleflight or integrated concurrent service exists. No dataset parser, generator, simulator, HTTP/PG service, benchmark CLI or evaluation pipeline; no real database parity or official benchmark claimed. Those are future authorized stages.

**S1 verdict: PASS** for cache engine and developer acceptance tests. Stop at S1; do not start S2.
