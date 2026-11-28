# Cache-aside HTTP application (S4)

`cachepol.service.create_app(config=None, *, database=None, policy_factory=create_policy)` returns a FastAPI app. The injected factory supports isolated tests; real execution always uses the S1 factory and real PostgreSQL Database. Importing modules does not connect, start a server or seed data. Lifespan opens the fixed pool and closes after requests drain. See [FastAPI lifespan documentation](https://fastapi.tiangolo.com/advanced/events/), consulted 2026-11-28; installed package behavior exercised in tests.

Launch from the repo after DB setup/seed/prewarm:

```powershell
.\.venv\Scripts\python.exe scripts/serve.py --policy lru_all --budget 360473 --profile core --port 18084
```

One Uvicorn worker, loopback, no access log, no trusted proxy headers. The number 360473 is the current S2 DB descriptor's effective total B, not a tuned value. Tiny examples explicitly use profile fixture and B=2500/2200; no generator minimum is applied in this service. Core ghost_fraction=0.10. Nondefault fraction requires profile ablation and a nonempty ablation_id. `ServiceConfig` is operational cache configuration, not a substitute for S5 descriptor/workload/run validation or official raw output.

## Endpoints

The three frozen endpoints keep their exact methods/routes. Frozen documents specify no reset/phase/prewarm route names or error DTO; the auxiliary local controls below are explicitly documented additions for lifecycle support, not replacements for frozen endpoints. No scientific schema was edited.

| Method/path | Response and behavior |
|---|---|
| GET `/items/{key:path}` | 200 raw `application/octet-stream`, exact bytes, `X-Cache: HIT` or `MISS` based on initial lookup |
| GET `/health` | Actual untimed `SELECT 1`; `{status:ok}` 200 or `{status:unavailable}` 503 |
| GET `/stats` | Local only: detached policy snapshot fields at top level plus actual DB/HTTP counters, active/generation/config/phase evidence |
| POST `/reset` | Local, idle only: strict policy_name/budget_bytes/ghost_fraction/profile/ablation_id body; fresh policy and zero workload counters, DB content unchanged |
| POST `/phase` | Local, idle only: `{phase:warmup|pre|scan|post|done}` in exactly that order; captures boundary evidence, preserves state/counters |
| POST `/prewarm` | Local, idle only: deterministic full DB scan, leaves cache/counters unchanged; maintenance barrier blocks item dispatch |

Controls require the actual socket peer to be loopback; forged X-Forwarded-For is insufficient. Launcher disables proxy-header trust. External bindings/multiple workers are unsupported for the core. Empty/malformed/oversized/NUL/invalid UTF-8 keys reject before lookup/SQL. URL-encode the key, including slash, percent, question/hash, space and Unicode. The raw URL key is decoded **exactly once** and kept verbatim, avoiding a discovered double-decoding issue in the installed in-process TestClient transport. Literal key `%2F` and slash key `/` therefore stay distinct; real loopback HTTP tests verify this too. Canonical endpoint prefix is `/items/`.

Item responses also carry measured `X-Service-Ms`, `X-DB-Select-Attempted`/`X-DB-Select-Ok` (0/1), optional measured `X-DB-Query-Ms`, and successful payload `X-Payload-SHA256`. Handler time includes lock/pool wait and integrity work until constructing the response; it does not include client network/body receipt. Query time is driver execute+fetch wall time, excludes pool acquisition, and is not pure server executor time or end-to-end HTTP latency. Both use monotonic perf_counter_ns. No p95/p99 or fake zero timing is emitted; absent query timing is an absent header. Stats latency fields remain null with reasons pending S5 client timing.

Errors for implemented routes use `{error:{code,message}}` with generic messages, no DSN/credentials/server SQL values. Invalid key/config/body is 422; missing row 404; database acquisition/execution/health/prewarm failure 503; payload corruption 502; active reset/phase or maintenance/finished phase conflict 409; external controls 403; closing application 503. Unknown routes retain framework 404. Error headers retain MISS when lookup occurred; invalid requests do not change policy counters. No database exception becomes a cache hit or fabricated successful payload.

## Request lifecycle and synchronization

Validate key; take the policy condition lock, reject closing/maintenance/finished run, increment active count and call lookup once; release lock. HIT returns validated cached bytes with no workload SQL. MISS acquires a DB connection and executes the one parameterized SELECT. Success with a present content-valid payload reacquires the lock and calls complete_miss exactly once; initial MISS header stays MISS. Successful zero-row result is 404 and has no completion. SQL/connection/integrity failure has no completion, rejection or new ghost marker. Request finalization decrements active under the same lock even on error.

No lock is held during pool wait/SQL, no request coalescing, hidden workload retry, TTL, prefetch, refresh, artificial delay or admission logic outside S1. Concurrent requests can all miss the same key and each execute actual SQL. Successful completions are serialized in completion order; S1 handles already-resident duplicate completions without new admission, eviction or LFU frequency increment. Two-hit can first reject, then admit, then duplicate; second completed request still returns MISS. Serial core order remains the research workload. Concurrency tests are correctness QA only.

Reset rejects while any item request or maintenance is active. It never routes an old completion to a new policy generation. New instance has empty resident/ghost state and reset DB/HTTP workload counters, same immutable DB content and fixed pool. Invalid reset preserves old state. Shutdown marks closing, rejects new items, waits for active requests/maintenance, then detaches observer and closes the pool. A drain timeout raises without closing the database under an active request. This is tested with a blocked origin, not claimed for abrupt OS termination.

## Counters, phases and evidence

Policy snapshot fields retain frozen S1 definitions. The policy subset of `/stats` validates the closed frozen snapshot definition; the entire stats object includes additional service fields and is not itself a frozen raw run record.

| Counter | Actual source |
|---|---|
| requests/hits/misses | Exactly one initial policy lookup per accepted item request |
| completed_misses/admissions/rejects/duplicates/evictions | Actual S1 completion only after valid origin bytes |
| db_select_attempts | Immediately before actual driver execute, after pool acquisition |
| db_select_ok | Execute+fetch completed, including zero-row results |
| db_errors | Connection/acquisition/cleanup failures + query execution failures |
| connection_errors/query_errors | Separate failure categories; a post-fetch cleanup failure can retain successful SELECT evidence |
| missing_rows | Successful SELECT returned no row; not a SQL exception |
| http_successes/http_errors | Accepted item processing outcomes, separate from DB success |
| failed_misses | Accepted MISS that failed/no completion, including missing/corrupt payload |
| payload_integrity_errors | Fetched/cache bytes fail deterministic content validation |

At an idle boundary, misses=completed_misses+failed_misses and requests=http_successes+http_errors. During requests stats also exposes active count; an SQL success can precede cache completion. Do not treat in-flight stats as completed phase totals. Administrative health/DDL/seed/verification/prewarm/statement-QA SQL never changes workload DB counters. PostgreSQL-side evidence and its failure limitations are detailed in DB_SETUP.md.

Warmup/pre/scan/post share one policy and cumulative counters. Controls enforce order; the future S5 driver enforces descriptor lengths and measurement windows. Phase history contains opening/closing frozen snapshots, policy/DB/HTTP counter deltas, and independently maintained phase memory maxima. Measured totals are pre+scan+post, excluding warmup; S4 creates no official run/percentile/recovery aggregate. Evaluation hot keys are derived outside service and never supplied to policies.

S3's private fixed-size scalar and byte-mutation observer is reused unchanged for phase memory. Each phase peak includes its opening resident+ghost state and every intermediate mutation. Items never call full snapshots or sort cache keys; snapshots are explicit boundary/control work. Tests verify a shrinking logical state yields `[1999,1999,1089,1089]` phase peaks while global max stays 1999.

## Verification and limits

`tests/test_db.py` and `tests/test_service.py` use clearly labeled isolated doubles. `tests/test_service_integration.py` starts the owned Compose PostgreSQL and real loopback Uvicorn servers; failure to start is a test failure, never a skip. It checks server/version/schema/seed, real SQL-side calls, original/counterexample simulator/oracle parity for all policies, encoded key identity, missing/corrupt payload, actual SQLSTATE 42P01, closed pool/refused TCP/stopped server, lock-driven concurrent misses/reset/stats, and administrative exclusion. The table-lock QA fixture blocks real SELECTs, not a service sleep.

`scripts/check_service_development.py` preserves per-request HTTP and PostgreSQL-side fixture evidence plus a preselected real-data subset: first 32 rows of each phase of cluster052 DB s25, 128 requests/policy, LRU and two-hit, identical B=360473, all 6896 keys seeded and identical prewarm/content. Each phase snapshot is independently checked. It is not an HTTP benchmark driver, full 12000-request parity or timed pilot. Fresh output/evidence paths are required; large temporary simulation adapter files stay ignored. Runtime is dirty precommit development provenance, with real HEAD/source hashes; no clean future candidate is invented.

Known limits: local development role/controls, one process/worker, strict immutable deterministic 1024-byte content model, UTF-8 key bound, PG/OS warm caches, handler/query timing only, logging/QA overhead outside official claims. The existing lock's TestClient transport emits a deprecation warning about httpx; it remains functional and is supplemented by real network tests, without changing dependencies. Full DB replay, end-to-end client timing, official raw run records, matched recovery and statistical evaluation remain S5/S6/S7 work. No official benchmark matrix or production performance claim.
