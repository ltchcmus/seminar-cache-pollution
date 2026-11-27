# S0.1 — findings resolved and G0 scientific contract frozen

Date: 2026-11-27, Asia/Saigon. Baseline: `f78506f10e9b90dc57f0d8fcddbb04e7902cf878`, branch main. Existing repository, Python 3.12.5 venv and dependency lock reused. No environment reinitialization or dependency installation.

## 1. Finding resolution matrix

| Finding | Resolution | Status |
|---|---|---|
| A01 administrative | Retain fresh repository and sole core ownership; no old repository precedence. | resolved |
| A02 High | SIM recovery 1000/post 30000; DB 200/post 6000; 3 windows, 0.95, end of third, explicit null/censor/trivial threshold semantics. | resolved |
| A03 Medium | New insertions only admissions, duplicate recency only including LFU, classified completed-miss rejections, separate ghost eviction, logical resident eviction bytes, caller exactly-once. | resolved |
| A04 Medium | Local seeded shuffle, identity seed derivation, nested replacement positions; exact predeclared minimum accounting for two-hit reserve, same effective B across policies. | resolved |
| A05 Medium | Detached pure JSON snapshot with sorted key lists, deterministic hot set and independent per-phase maximum including opening state. | resolved |
| A06 Medium | Client HTTP timing separate from server/PG, explicit measured wall intervals/units, nearest rank, failure and missing-value semantics. | resolved |
| A07 scope | Pinned cluster052/017 retained; no automatic fallback; S2 acquisition still pending. | resolved |
| A08 fixture mapping | Preserve intentional normalized-prefix/one-byte mapping and all fixture bytes. | resolved |
| A09 aliases/peaks | Explicit rejection/resident-eviction adapter names, separate ghost counters, maximum rather than peak subtraction. | resolved |

Critical findings: none recorded in S0. Only original High finding A02 is resolved. Full finding, approved resolution, affected paths, scientific impact and verification matrix: CONTRACT_DECISIONS.md. No unresolved S0 finding remains.

## 2. Concrete contract changes

Contract/config/new descriptor/raw schema version increased from 1 to 2. Added normative SCHEMA.md and machine JSON Schema with eight named definitions (configuration, descriptor, snapshot, request, phase summary, recovery, run, recovery aggregate). Default schema root validates configuration; record definitions are addressable through local fragments. Cross-field/time/accounting invariants are explicitly normative beyond structural schema validation.

Added descriptor fields for nominal/minimum/effective budget adjustment, base working set, maximum base-entry cost, reserve, Python/RNG identity and fingerprints, layer recovery settings and explicit ablation labeling. `budget_bytes` is the effective total budget. Scan key namespace uses trace/layer workload group and scan offset, excluding capacity/policy/repeat. New v2 raw moves recovery to a post-only run-level object. Historical fixture-only v1 raw_example remains unchanged and must be rejected as research evidence. Historical S0 provenance/report stay immutable; current freeze hashes are separate in docs/s01/freeze_manifest.json.

Research question, primary medium-budget/25%-scan serial PostgreSQL comparison, original baseline/proposed change, LFU supplement, pinned traces, phase lengths and repeats remain unchanged. This is scientific definition freeze for implementation; S7 candidate/data/machine/pilot freeze remains required before official execution.

## 3. Final policy semantics

Positive integer B, bool rejected; finite 0<g<1, core g=0.10, nondefault explicitly labeled ablation only. Ghost reserve floor(B*g), two-hit resident B-reserve, no borrowing; baseline LRU/LFU all B. Resident logical cost=payload+UTF-8 key+64; ghost cost=UTF-8 key+32. Bounded resident and ghost state only.

Lookup increments requests and exactly one hit/miss. Completed misses do not increment them again. New insertions alone count admissions; duplicate returns admitted=true/zero eviction, touches recency only and increments neither frequency nor admissions. Reject once per completed miss declined admission, classified first-touch/oversized resident/oversized ghost. DB errors never call completion or count rejection. Resident and ghost eviction/bytes are separate; admission removes ghost without ghost-eviction count. Caller owns exactly-once completion, no request-history registry.

Snapshot is a pure detached JSON copy; resident_keys/ghost_keys are sorted unique string lists. Hot set uses ceil(1% distinct pre keys), at least one if nonempty, frequency descending/key ascending, evaluation only. Phase peak includes opening state and mutations, with O(1) scalar accounting and key snapshots at phase boundaries; never subtract global peaks.

## 4. Final recovery

Nonoverlapping post windows: SIM 1000 across 30000 requests, DB 200 across 6000; 30 windows each. Three consecutive windows must each meet >=0.95 of their corresponding matched no-scan control hit rates. Recovery is requests through the end of the third qualifying window, minimum 3000 SIM/600 DB. Controls match trace/layer/policy/B/base/load/repeat block. Zero-control threshold is flagged as trivial with absolute hit-rate gap in percentage points. No qualifying triple gives recovery_requests=null, recovery_censored=true and censor limit=full post length. Median uses recovered runs only, always with recovered/censored counts. Missing/invalid controls are unavailable with reason, not observed censoring. No direct cross-layer workload equivalence.

## 5. Final RNG and minimum budget

CPython 3.12.5 local Random(20261127), reset per trace/layer with identity seed derivation. Shuffle range(scan length) once, choose first round(f*scan length) offsets and apply in sorted order. Nested fractions, invariant across capacities/policies/repeats; no global random mutation. SHA256 fingerprints use compact ASCII JSON integer arrays without newline. Generated keys never enter base working-set sizing; unchanged requests keep order.

W=sum of distinct real base-entry logical costs; Cmax=max such cost, K=16*Cmax, g=p/q. Nominal=floor(capacity_fraction*W), minimum=floor((K-1)*q/(q-p))+1, effective=max(nominal,minimum). All arithmetic uses declared decimal rationals/integer floors. Record nominal, minimum, effective budget_bytes, adjustment flag and partition bytes. This exact minimum is smallest B satisfying B-floor(B*g)>=16*Cmax; verified at B and B-1. No prior conflicting minimum was frozen. Tiny test fixtures retain explicit B=2500/2200; minimum applies to core workload generation, not fixture replay.

## 6. Counter and timing definitions

Requests=hits+misses; completed_misses=admissions+rejects+duplicate_completions; rejects=sum of its three exclusive reasons. Policy admission_rejects maps to phase rejects, policy evictions to phase resident_evictions. Ghost eviction counters separate; evicted_bytes includes full resident logical entry costs.

perf_counter_ns integer process-local ns. Serial HTTP latency=(end-start)/1e6 ms; client http_roundtrip_ms is separate from separately instrumented server service_ms and PG db_query_ms. Each phase wall interval starts immediately before its first dispatch after controls and ends immediately after final request termination, including errors/timeouts/in-window overhead. measured_wall_s=sum(pre,scan,post duration_s); exclude warmup, controls, seed, health and prewarm. Full workload wall_s includes warmup/possible boundary gaps and is not the throughput denominator. Warmup policy state/counters retained.

Nearest-rank p50/p95/p99 only successful content-valid HTTP requests; failures separately reported. Throughput=successes/measured wall seconds. Actual SELECT attempts/1000=1000*attempts/all issued, including failed attempts. SIM reports modeled misses/1000, actual DB/HTTP fields null with reasons. No unknown measurement is invented as zero.

## 7. Actual fixture evidence

| Fixture | Policy | Misses | Hits | Misses excluding warmup | Admissions | Rejects |
|---|---|---:|---:|---:|---:|---:|
| Original B=2500 | lru_all | 6 | 4 | 5 | 6 | 0 |
| Original B=2500 | lru_twohit | 6 | 4 | 4 | 2 | 4 |
| aabbaabb B=2200 | lru_all | 2 | 6 | N/A | 2 | 0 |
| aabbaabb B=2200 | lru_twohit | 8 | 0 | N/A | 4 | 4 |

Independent existing slow list oracle, no production policy import. All eight fixture SHA256 entries and every fixture file remain byte-for-byte equal to S0; no expected result changed. All 37 Kit inventory hashes reverified. Detailed vectors/counters: docs/s01/fixture_verification.json and verification.json. These are test fixtures, not research results or production-policy tests.

## 8. Actual commands and exit statuses

From repository root, V below abbreviates `.venv/Scripts/python.exe`; exact argv/output/status is retained in docs/s01/commands.json.

| Command/check | Exit / result |
|---|---|
| git rev-parse HEAD | 0, baseline confirmed before commit |
| git branch --show-current | 0, main |
| V --version | 0, Python 3.12.5 |
| V -m pip check | 0, no broken requirements |
| V docs/s0/verify_fixtures.py | 0, original/counterexample and all fixture hashes verified |
| V docs/s01/verify_contract.py | 0, 16 JSON files decoded with duplicate-key/nonfinite rejection; 8 schema definitions checked; 54 budget boundary cases; 30 invalid structural examples rejected; finite RNG/recovery/hot-set/timing arithmetic; immutable fixtures/core/environment/history; 8 freeze artifact hashes |
| git diff --check | 0 |

The stdlib schema guard intentionally supports exactly the keywords used by the checked schemas and rejects unknown keywords; it is not a general-purpose JSON Schema library or the future research-results verifier. Positive/negative in-memory examples are synthetic structural inputs, never stored as research manifests. Runtime duplicate-completion, snapshot purity and DB behavior remain future S1/S4 tests, not claimed PASS. No pytest suite was run in S0.1 because there is still no engine/test implementation.

An attempted delete/add of the same audit path was rejected by apply_patch before mutation; corrected with one file rewrite. Inspection also found a Windows-default decoding error in arrow text in SCHEMA.md; restored UTF-8 explicitly. These actual editing corrections are recorded in AI-LOG.md. Subsequent checks succeeded.

## 9. Files changed

Modified: README.md, AI-LOG.md, docs/CONTRACT.md, docs/EXPERIMENT_PROTOCOL.md, docs/CONTRACT_AUDIT.md, measure/scenarios.json.

Added: docs/CONTRACT_DECISIONS.md, docs/SCHEMA.md, docs/schemas/contract.schema.json, docs/S01_REPORT.md, docs/s01/verify_contract.py, docs/s01/freeze_manifest.json, docs/s01/verification.json, docs/s01/fixture_verification.json, docs/s01/commands.json.

Untouched: all tests/fixtures bytes, original oracle, historical S0 reports/logs/provenance, dependency intent/lock, pyproject, environment and core package initialization. No source implementation, dataset download or measured result added.

## 10–12. Commit, blockers and verdict

Commit message: `docs: resolve audit findings and freeze scientific contract`. This report is included in that commit; obtain its exact SHA with `git log -1 --format=%H -- docs/S01_REPORT.md`. Final response records actual SHA, commit/whitespace exit codes and post-commit status. No remote created or push attempted.

Remaining S0.1 blockers: none. Dataset availability/local hash recomputation remains S2, implementation tests S1 onward, and S7 pilot/candidate/data/machine freeze plus Hậu's independent QA/official execution remain future work. No official benchmark, performance claim or human teammate acceptance implied.

**S0.1 verdict: GO — G0 scientific contract v2 frozen under explicit user approval.** Stop at S0.1; no S1 work was performed.
