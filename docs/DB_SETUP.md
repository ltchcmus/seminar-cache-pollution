# Local PostgreSQL setup (S4)

Verified 2026-11-28, Asia/Saigon, on the existing Windows/Python 3.12.5 environment. Actual PostgreSQL: **16.15**, Alpine build, UTF8, locale C. `docker-compose.yml` pins `postgres:16.15-alpine@sha256:aa6cb33cf4c19c765cefcf48d96176258800870a9a1e930ad126200f9d825139`. Compose project `cachepol-s4` owns its network, `cachepol-s4-postgres-1` and `cachepol-s4_pgdata` volume. Existing unrelated containers/volumes are not touched.

## Start and configure

Install the existing lock/editable package as documented in README. No S4 dependencies added. Docker Desktop must run Linux containers. From repository root, on first use:

```powershell
.\.venv\Scripts\python.exe scripts/local_db.py init-env
docker compose config --quiet
docker compose up -d --wait postgres
.\.venv\Scripts\python.exe scripts/local_db.py init
.\.venv\Scripts\python.exe scripts/local_db.py health
```

`init-env` creates a random development password in ignored `.env` and refuses to overwrite an existing file. It does not print the password. `.env.example` contains a nonworking placeholder, not credentials. Keep the original .env when reusing this volume: PostgreSQL initialization variables do not change the password of existing data. Do not delete a volume to repair an authentication error. The local helper reads only the two documented .env keys, with process environment precedence, and never changes global environment variables.

DB listens only on `127.0.0.1:55434` (override `CACHEPOL_DB_PORT` before first startup if needed). User/database `cachepol`; password is `CACHEPOL_DB_PASSWORD`. The development role owns schema/QA extension; it is not a production deployment configuration. Service is host Python with one HTTP worker; no API container or Dockerfile is necessary. Fixed connection pool min=max=2, autocommit, one pool maintenance worker, 3s acquire/startup timeout, 3s SQL statement timeout, prepared statement promotion disabled. Identical for every policy. Docker caps PostgreSQL at one CPU, 512 MiB memory, 128 MiB shared memory and 128 MiB shared_buffers; do not vary those between policies.

`pg_isready -U cachepol -d cachepol` is the container healthcheck. Application `/health` separately executes actual `SELECT 1`, so container readiness alone is not treated as application connectivity proof.

## Schema and data

```sql
CREATE TABLE IF NOT EXISTS items (
  key text PRIMARY KEY,
  payload bytea NOT NULL CHECK (octet_length(payload)>0)
);
```

Keys remain exact text, including Unicode, slash, percent, SQL metacharacters, spaces, question/hash characters. No hashing/normalization of key identity. Supported HTTP/seed keys are nonempty valid UTF-8 without NUL and at most 1024 UTF-8 bytes (all prepared core keys fit). Payload is the shared deterministic SHA256(UTF-8 key) digest repeated/truncated to 1024 bytes in core. SQL reads are parameterized exactly `SELECT payload FROM items WHERE key=%s`. SQL values are never string interpolated.

Prepare data using the already implemented S2 commands in WORKLOAD.md if needed, then:

```powershell
.\.venv\Scripts\python.exe scripts/local_db.py seed
.\.venv\Scripts\python.exe scripts/local_db.py seed
.\.venv\Scripts\python.exe scripts/local_db.py prewarm
```

The seed helper checks each DB descriptor/workload checksum/count and reads the **union of both 12000-row DB workloads**, including base no-scan keys and every generated scan key. Actual expected union: 6396 base+500 scan=6896 distinct keys, shared by every policy. Seed does not store policy admission state. QA fixture keys may additionally exist in this local development volume and are reported separately; they are the same for both policies.

`Database.seed` validates keys/bytes/specification before SQL, COPYs a sorted mapping into a transaction-local staging table, inserts absent keys with `ON CONFLICT DO NOTHING`, then verifies every staged key/payload against actual stored bytes. It reports requested/inserted/verified/total rows. Existing conflicting bytes raise an integrity error and roll back the entire seed transaction; no silent update, truncate or deletion. Extra existing rows are retained. Calling seed twice reports zero new inserts on the second call. Seed/verification/DDL queries are administrative and never increment workload counters or share the exact workload SELECT statement shape.

The service checks actual fetched payload integrity **before** cache completion; it returns 502 and creates no admission/ghost marker for corrupt bytes. It never synthesizes a replacement payload to conceal database corruption.

## Prewarm and SQL evidence

Prewarm streams the full table in deterministic `ORDER BY key COLLATE "C"`, reads all payload bytes and returns row count, bytes and a length-delimited content SHA256. It does not touch the application cache or workload counters. `/prewarm` enforces a no-active-request maintenance barrier. CLI prewarm assumes the operator has stopped workload traffic. Use identical content/procedure before each policy. PG/OS caches are warm and uncontrolled in the wider system; no cold-cache claim, OS-cache drop or privileged flush.

Compose loads `pg_stat_statements`; initialization creates its extension in the owned database. S4 QA independently queries normalized statement `SELECT payload FROM items WHERE key=$1`, filtered to the current database. Before/after PostgreSQL `calls` and `rows`, query text and query IDs are stored in compact development evidence. Fixture QA samples deltas after each HTTP request, proving one completed SELECT per successful miss and zero per hit. This extra QA SQL occurs between requests and is applied equally; it is not an official timed experiment. No server statistics are reset and no synthetic SQL log is generated.

PostgreSQL statement statistics count completed statements, including successful zero-row results; they do not prove that failed/unreceived SQL ran to completion. The application's `db_select_attempts` records entry into actual driver execute after acquiring a connection; it includes execution errors. A network failure can occur before server receipt. Connection acquisition failure records db_errors/connection_errors with zero SELECT attempts. Failed execution records db_errors/query_errors; no retry of a workload SELECT. Pool background connection replacement is infrastructure maintenance, not workload SQL replay. QA also verifies real SQLSTATE 42P01, refused TCP, closed pool and stopped PostgreSQL. See [PostgreSQL 16 pg_stat_statements documentation](https://www.postgresql.org/docs/16/pgstatstatements.html) and [Psycopg pool documentation](https://www.psycopg.org/psycopg3/docs/advanced/pool.html), consulted 2026-11-28; behavior additionally checked against the installed versions.

## Stop, preserve and troubleshoot

Finish requests, stop the host service with Ctrl+C, then:

```powershell
docker compose stop postgres
# To remove only this project's containers/network while retaining the volume:
docker compose down
```

`stop`/restart were actually exercised. The integration outage test stops/restarts only this project and repairs its own idle test connections afterwards. Do not run the QA suite alongside an app/benchmark. `down` is the documented optional container cleanup; never add `-v` or prune unrelated containers/volumes. No automatic data-volume deletion is implemented.

If port is occupied, inspect the owner; do not kill it. Choose an unused local port consistently in .env and Compose. If health fails, inspect `docker compose ps` and `docker compose logs postgres` locally; never paste credentials/config dumps. Use `docker compose config --quiet` for validation without printing the password. Authentication errors on reused volumes require restoring the matching local credentials or an explicit owned-database password change. Missing prepared CSVs require S2 preparation, not synthetic replacement data. Corrupt seed content fails and stays available for inspection. Tests fail rather than silently skipping real PostgreSQL.
