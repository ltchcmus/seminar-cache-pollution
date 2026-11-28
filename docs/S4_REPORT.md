# S4 — real PostgreSQL cache-aside HTTP application

Date: 2026-11-28, Asia/Saigon. Developer implementation/QA for Công; no independent Hậu acceptance or official measurement. All numeric replay evidence below is fixture/development only.

## 1. Starting/final SHA and preflight

Starting `847b6723751886ca638bed576a673b10fa15d2df`, local=remote feature after fetch, branch `feat/research-core`, clean initial tree. Main local/remote remained `70fa2f0452de932a786d9eeeb71fe71dceb4acbf`. Baseline full pytest **493 passed in 65.24s**, exit0. No user changes overwritten. Final SHA is the commit introducing this report: `git log -1 --format=%H -- docs/S4_REPORT.md`; a commit cannot embed its own SHA. Literal local/remote final SHA and post-push status are in the final handoff. Repository: https://github.com/ltchcmus/seminar-cache-pollution.

## 2. Created/changed files

Added `docker-compose.yml`, `.env.example`, `src/cachepol/{db.py,service.py}`, `scripts/{local_db.py,serve.py,check_service_development.py}`, `tests/{test_db.py,test_service.py,test_service_integration.py,service_support.py}`, `docs/{DB_SETUP.md,SERVICE.md,S4_REPORT.md}`, and compact `docs/s4/` command/failure/JUnit/environment/launcher/parity/security evidence with stage-only review helpers. Updated `.gitignore`, README and AI-LOG. No dependency changes. S1–S3 source, previous tests/fixtures, S2 versioned metadata/workloads and scientific configuration/schema unchanged.

README was explicitly required to gain actual setup/run instructions; only operational status/runbook changed, with scientific question/comparison preserved. Its hash therefore changes from the historical S0.1 inventory. The historical inventory is not rewritten. Seven other normative frozen artifact hashes remain identical; review records the authorized README exception and verifies 38 protected baseline files.

## 3. Application architecture

Host Python FastAPI app, one Uvicorn worker and actual PostgreSQL in owned Compose project. `create_app(config=None, *, database=None, policy_factory=create_policy)` supports isolated unit injection but actual app uses real Database/S1 factory. Fixed two-connection pool; no SQLite, in-memory experiment backend, policy duplication, simulator import in production service or hidden SELECT retry. No DB connection/server/seed at import. Startup opens pool; shutdown drains and closes it.

## 4. Actual API

| Route | Behavior |
|---|---|
| GET `/items/{key:path}` | Frozen endpoint, 200 raw bytes, initial-lookup X-Cache HIT/MISS, integrity SHA and measured handler/query headers |
| GET `/health` | Frozen endpoint, actual SELECT1;200/503 |
| GET `/stats` | Frozen local endpoint, snapshot fields+actual SQL/HTTP counters and operational phase/config/generation evidence |
| POST `/reset` | Auxiliary local idle control, strict config, fresh policy/counters |
| POST `/phase` | Auxiliary local idle control, ordered warmup/pre/scan/post/done boundary snapshots/deltas/peaks |
| POST `/prewarm` | Auxiliary local idle control, deterministic full-table scan, no application fill |

Frozen documents prescribe the first three routes but no names/DTO for auxiliary lifecycle/error controls. Those additions are documented in SERVICE.md, without renaming frozen routes or editing scientific schema. Implemented-route errors use `{error:{code,message}}`; 422 invalid,404 missing,502 integrity,503 DB/closing,409 lifecycle conflict,403 external controls. Stats' policy subset validates frozen snapshot; the augmented stats body is not a raw research run. Query and handler times are separate from S5 client E2E; no percentiles fabricated.

## 5. Docker/PostgreSQL versions/status

Actual Docker Engine29.6.1, Compose5.3.0; PostgreSQL16.15 on x86_64-pc-linux-musl, UTF8, preload `pg_stat_statements`, extension1.10. Pinned image `postgres:16.15-alpine@sha256:aa6cb33cf4c19c765cefcf48d96176258800870a9a1e930ad126200f9d825139`. Config validation exit0, startup `up -d --wait postgres` healthy, actual SQL/HTTP healthy. Local DB port127.0.0.1:55434, API launcher127.0.0.1:18084, one worker. Compose fixes CPU/RAM/shared buffers identically across policies. Python3.12.5/FastAPI0.165.0/Uvicorn0.54.0/Psycopg3.3.9/pool3.3.3; full versions in environment.json. After verification, owned API child and PostgreSQL were stopped; volume retained, unrelated projects untouched (cleanup.json). Restart with documented Compose command.

## 6. Schema

`items(key text PRIMARY KEY, payload bytea NOT NULL CHECK(octet_length(payload)>0))`. Exact key identity; parameterized `SELECT payload FROM items WHERE key=%s`. No admission metadata in DB. Unicode/slash/percent/space/question/hash/SQL metacharacters tested. Supported nonempty UTF-8 text, no NUL, max1024 key bytes; all core keys fit. Raw URL decoded exactly once. Literal `%2F` stays distinct from slash. No key hashing/normalization.

## 7. Seed and integrity

Both actual S2 DB workloads (12000 rows each) produce one shared union: **6396 base+500 generated scan=6896 keys**, payload1024 bytes. First seed actually inserted6896, verified6896; repeated QA seed inserted0, verified6896. This development volume has **6912 rows**, including16 shared QA fixture/special keys. Same content/prewarm for every policy, never policy-dependent seed. Transaction-local COPY staging, absent insert, complete key/payload comparison, rollback on existing conflicting bytes. Seed/verification/DDL excluded from workload counters. Conflicting seed rollback independently checked; corrupt stored content fails HTTP integrity before any completion. No silent correction of DB bytes. Compact workload receipts/SHA values in development.json and initial_seed.txt.

## 8. Cache-aside lifecycle

Exactly one lookup per accepted item request. HIT returns resident bytes and causes zero workload SELECT. MISS executes one actual parameterized SELECT; only a present integrity-valid payload leads to exactly one locked complete_miss. Response retains initial MISS even on second two-hit admission. Missing/error/corrupt read has no completion, rejection or ghost marker. No coalescing, artificial delay, prefetch, TTL, refresh, hidden workload retry or admission logic outside S1.

## 9. Synchronization/reset safety

Condition/RLock covers lookup, completion, snapshot, generation and control mutations; released through pool wait/SQL. Reset/phase/prewarm reject active requests with409. Reset swaps to a new empty policy and resets workload counters only while idle; database content/pool unchanged. No old request can complete against a new generation. Concurrent same-key reads all execute SQL; S1 duplicate completion preserves single admission/memory and LFU frequency semantics. Shutdown rejects new work and waits for active/maintenance completion; drain timeout does not close pool under active request. Covered with blocked unit origin and real PostgreSQL ACCESS EXCLUSIVE table lock, not a service delay.

## 10. Actual SQL counters

`db_select_attempts` increments immediately before driver execute after acquiring connection, not from miss count. `db_select_ok` increments after execute+fetch, including zero-row result. `db_errors=connection_errors+query_errors`; missing_rows separate. Connection acquire/closed-pool failure has zero SELECT attempts. Query exception has attempted SQL but no success. Post-fetch cleanup/conversion errors retain actual attempted/ok metadata. `http_errors`, failed_misses and integrity errors distinguish successful SQL from failed HTTP. Idle misses=completed_misses+failed_misses. Health/seed/prewarm/admin/QA queries excluded. No retry of failed workload SQL; pool background connection replacement is separately documented infrastructure behavior.

## 11. Independent SQL evidence

Actual PostgreSQL `pg_stat_statements` query ID/text/calls/rows, normalized `SELECT payload FROM items WHERE key=$1`, scoped to owned DB. Six tiny parity cases record before/after **each request**, proving hit0/miss1 completed workload SELECT; each case and real subset also has cumulative independent before/after. Python counters agree but do not supply these independent numbers. No fabricated SQL log/reset. Statement QA runs between fixture requests equally for policies, not as official timed measurement. Completed statement stats include zero-row reads but cannot prove failed/unreceived SQL completed; driver attempts and actual failed SQLSTATE42P01 are separately retained. JUnit property `actual_postgres_sqlstate=42P01` confirms actual server error.

## 12. Original simulator–HTTP parity

Exact shared fixture input hash, B2500, ten requests/eight measured. Same S3 replay and independent timestamp/list oracle; real HTTP/PostgreSQL outcomes match each request, all policy scalars, phase snapshots/deltas/peaks, admissions/rejections/evictions/bytes and measured warmup exclusion. Hot-set resident subsets verified from matched boundary states.

| Policy | Total misses / actual SELECTs | Measured misses / actual SELECTs | Total hits |
|---|---:|---:|---:|
| lru_all | 6 | 5 | 4 |
| lru_twohit | 6 | 4 | 4 |
| lfu_all | 5 | 4 | 5 |

LFU independently expected, not copied from LRU/two-hit. Actual per-request SQL delta evidence in development.json; synthetic legacy fixture latency is never reused.

## 13. Counterexample parity

`aabbaabb`, B2200, 1024-byte values, ASCII one-byte keys, explicit fixture phases2/2/2/2. No minimum adjustment. LRU2 misses/6 hits, two-hit8 misses/0 hits, independent LFU2 misses/6 hits. Actual completed SQL calls2/8/2 respectively, matching S3/oracle. Same DB content across policies.

## 14. Real integration results

**22 actual PostgreSQL+loopback HTTP tests**, no skip: schema/version/health/encoding, idempotent seed+rollback, admin exclusion/prewarm, six original/counterexample policy cases, seven encoded-key cases, missing/corrupt row, real query failure, connection failure, three concurrency cases and actual Docker PostgreSQL outage/restart. These are distinct from **64 mock/unit tests** (30 DB+34 service). Integration fixture starts owned Compose; Docker/PG failure causes FAIL, never fallback/mock/skip. Actual API launcher also run as child process and verified health, real-key bytes1024/SQL success, then stopped after active0 (launcher.json).

## 15. Database/error handling

Actual zero-row SELECT yields404, SQLok/missing increment, no completion. Actual modified bad BYTEA yields502, SQLok/integrity error, no ghost/admission; original bytes restored after QA. Actual search_path isolation produces PostgreSQL42P01 and HTTP503; no cache completion/reject. Closed real pool and refused local TCP connection are verified. Stopping the owned PostgreSQL container yields item/health503 without admission, then Compose restart and explicit idle test pool repair succeed. Invalid key/config/policy/budget/fraction/body rejected before mutation; invalid reset preserves old state. Errors expose generic codes/messages, no credentials. Shutdown drains correctly or times out safely. All failure evidence retained.

## 16. Concurrency and memory

Three simultaneous same-key initial misses: three actual SELECTs and completions for each policy, one new admission; LRU/LFU duplicate2, two-hit first-touch reject1/admission1/duplicate1. Stats stays accessible while SQL is blocked, reset/phase409, cache bytes bounded. No policy-generation leakage. Item-path spy confirms zero full snapshots/sorts per item; explicit control snapshots only. HTTP shrinking-state phase peaks `[1999,1999,1089,1089]` include opening states, not global-peak subtraction. S1 private byte-mutation observer reused unchanged. Core experiment remains serial/single-worker; no concurrency performance claim.

## 17. Real-data development smoke

Fixed in advance: **first32 requests of each original phase** from `cluster052-db-c05-s25`, 128 requests/policy, preserve source seq/key, B360473, same entire6896-key seed and identical deterministic full-table prewarm digest. LRU and two-hit only, as primary DB policies. Oracle verifies phase snapshots and all outcomes. No errors; actual PG-side calls112 for LRU and121 for two-hit, measured excluding warmup81/89. These are **DEVELOPMENT ONLY accounting results**, not a favorable-effect claim, latency finding, full12000-request parity or pilot. Six tiny parity cases54 requests + subset256 =310 HTTP requests in compact development capture. Zero official matrix runs; no scenario/repeat reduction.

## 18. Full pytest and checks

Actual commands/status in docs/s4/commands.json, text/JUnit/environment logs:

```text
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m pytest -q tests/test_db.py tests/test_service.py
.venv/Scripts/python.exe -m pytest -q tests/test_db.py tests/test_service.py tests/test_service_integration.py --junitxml=docs/s4/focused.xml -o junit_family=xunit1
.venv/Scripts/python.exe -m pytest -q --junitxml=docs/s4/final.xml -o junit_family=xunit1
.venv/Scripts/python.exe scripts/check_service_development.py --output-dir data/s4-development/qa-01 --evidence-path docs/s4/development.json
.venv/Scripts/python.exe docs/s4/check_launcher.py
.venv/Scripts/python.exe docs/s4/capture_environment.py
.venv/Scripts/python.exe docs/s4/check_stage.py
.venv/Scripts/python.exe -m pip check
git diff --check
git diff --cached --check
```

Baseline493 passed/65.24s. Initial unit **1 failed/60 passed/1 warning/1.95s**; failure below preserved. First expanded focused **82 passed/15.96s**, final focused **86 passed/25.35s**. Final full **579 passed,1 warning in76.34s**, zero failures/errors/skips, exit0. Isolated final unit command after PostgreSQL was stopped: **64 passed/1.44s**, same one warning, demonstrating those tests use no real DB. The warning is installed Starlette TestClient deprecation of httpx transport; no dependency upgrade/suppression to hide it, and real Uvicorn/network integration passes. Existing47 lock pins unchanged; pip reports no broken requirements. Docker validation/startup, seed/prewarm/health, SQL/parity/smoke, actual launcher and scope/security review exit0. Whitespace/staged publication checks are verified during final publication. Failure-log presentation is normalized to LF/trailing-whitespace-free text without changing assertion contents/results.

## 19. Actual bugs/corrections

Initial `%2F` unit regression failed422: installed TestClient transport decodes `request.url.path` again. Changed app to strict single raw-URL decoding, preserving original encoded key identity; kept unit and real-network regression. Review strengthened SQL attempted/ok metadata for row conversion/connection cleanup failure and added the post-fetch cleanup unit case. Added no-full-snapshot and opening phase-peak checks. No S1 algorithm/source change, test skipping or expected-output tuning to conceal policy mismatch. Optional old postgres:16-alpine alias inspection failed before explicit16.15 pull; pinned actual digest. One cleanup Python -c wrapper failed from nested PowerShell quoting before Docker executed; simplified template, retained excerpt, correct cleanup exit0.

## 20. Verified startup/run/stop

```powershell
.\.venv\Scripts\python.exe scripts/local_db.py init-env  # first use only; existing .env is preserved
docker compose config --quiet
docker compose up -d --wait postgres
.\.venv\Scripts\python.exe scripts/local_db.py init
.\.venv\Scripts\python.exe scripts/local_db.py seed
.\.venv\Scripts\python.exe scripts/local_db.py prewarm
.\.venv\Scripts\python.exe scripts/local_db.py health
.\.venv\Scripts\python.exe scripts/serve.py --policy lru_all --budget 360473 --profile core --port 18084
# Finish requests, Ctrl+C the API; then:
docker compose stop postgres
```

Setup/seed/prewarm/health and actual launcher exercised. Launcher QA terminates only its owned PID after active0; graceful drain verified separately through actual HTTP server lifecycle and unit shutdown tests. Cleanup retained named volume/ignored .env. `docker compose down` without -v is documented optional container cleanup, not claimed executed; no volume removal/prune occurred.

## 21. AI log

AI-LOG.md records actual backend/service/instrumentation use, independent SQL approach, double-decoding regression, reviewed counter metadata, deterministic subset selection, explicit README update and operational quoting/image-probe failures. No invented independent human QA, clean future candidate or official result. Development provenance records actual S3 HEAD/dirty flag plus exact current DB/service/policy/payload/Compose hashes; review checks those against final source.

## 22. Commit/push/security

Stage commit `feat: implement PostgreSQL cache-aside HTTP service`, after tests, only `origin/feat/research-core`. Final handoff verifies literal local=remote SHA, clean tree/tracking and unchanged main. No force/history rewrite/merge. Publication review scans candidate tracked/unignored files, credential/private-key patterns, actual ignored password absence, environments/large data, baseline source/test/data/pin immutability and development fingerprints. No findings. Only nonworking credential example committed; real .env, database volume, downloaded traces, workloads, temporary QA data and launcher logs excluded. Actual command outcomes/failures preserved.

## 23. Limitations/blockers

No S4 blocker. Local development role/loopback controls; no production deployment claim. Immutable1024-byte payload model, key UTF-8 bound, single-process core, warm PG/OS caches. Statement stats measure completed calls, not failed SQL receipt; SQL driver attempts and HTTP errors remain separate. Handler/query timing is not client E2E; no p95/p99 collected. TestClient deprecation warning remains visible. Current development volume contains16 extra QA keys shared equally; official work later needs a dedicated clean environment/content, never implicit deletion of this volume. Full12000-request HTTP parity, timed pilot, benchmark/reproduction driver, raw official run writer, recovery/statistical evaluation and independent Hậu QA remain future authorized stages. No official20-run DB matrix, scientific config change, main merge or S5 implementation.

## 24. S4 verdict and acceptance gate

**S4 PASS**, subject to actual publication verification reported in final handoff. Technical acceptance11/11: real Docker PG; real HTTP→DB; S1 policies; independent SQL evidence; original parity; counterexample parity; DB errors; synchronization/reset safety; real integration/full pytest; runbook; stage commit/push. Developer acceptance only, no teammate signoff inferred. Stop at S4.
