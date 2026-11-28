# Runtime reliability investigation

## F13-01 · Docker startup diagnosis

Docker Desktop was running on WSL2 through the desktop-linux context. The prior exact Windows error was a missing dockerDesktopLinuxEngine pipe. Historical trigger is **ROOT_CAUSE_UNKNOWN**. A process-scoped DOCKER_HOST override reproduced the error on a different nonexistent pipe while the shared Engine stayed operational. The pre-fix CLI surfaced a generic CalledProcessError. The F1.3 CLI gives safe messages for Engine connectivity, Compose validation or PostgreSQL startup. [Environment](evidence/f1_3/environment.json) · [Before/after](evidence/f1_3/docker-diagnostic-before-after.json)

## F13-02 · PostgreSQL COPY cancellation

The F1.2 server log identifies COPY seed_input FROM STDIN and canceling statement due to statement timeout. This establishes the server timeout as the immediate mechanism. The reason the earlier COPY exceeded 3 seconds remains unverified. Simultaneous QA activity or contention remains possible.

An isolated connection used a QA-only 10 ms SQL timeout to force PostgreSQL SQLSTATE 57014. Server logs show COPY canceled part-way through its input. Independent SQL found zero accepted rows. The same one-connection pool recovered and seeded 3,000 exact deterministic payloads after restoring its original setting. Re-seed inserted zero. The historical failed run preserved a failure marker without a completion receipt. Production statement and HTTP timing settings are unchanged. [Actual PostgreSQL messages](evidence/f1_3/postgres-faults.json)

## HTTP, SQL and pool isolation

Tests use an exclusive SQL table lock or a reserved loopback port. Canceling the query or terminating the identified isolated backend produces one attempted failed SELECT, HTTP 503 and no resident or ghost admission. pg_stat_statements supplies independent counts of completed application statements, including completed zero-row queries. A failed attempt may never reach PostgreSQL or complete there. Exhausting the private pool fails before any SELECT, then connection reuse produces MISS followed by HIT. The existing real PostgreSQL suite covers server outage and restore.

Concurrent control requests fail with 409 while old-generation work remains active. Single- and multi-request resets, concurrent same- and different-key misses, a simultaneous cached HIT, duplicate completion accounting, old-generation client timeout and later empty generations are covered. Graceful shutdown drains an actual blocked SELECT and closes the pool. The production Uvicorn launcher returns startup failure when no PostgreSQL connection is available.

## Interruption and resource stability

Deterministic interruption injection runs the real SIM, HTTP and gzip writer paths, retaining attempt markers, partial evidence and earlier receipts. A failed or incomplete root cannot be reused or presented as raw-complete. F1.2 evaluation finalization faults execute again in the normal suite.

Three bounded runs of 30,000 operations per policy observe CPU/RSS and snapshot isolation for high-cardinality and repeated keys with mixed sizes. Logical resident plus ghost usage stays within B and state is disjoint. RSS remains allocator- and host-dependent. Service restart and pool teardown use a private DB. See the technical and publication reports for measured scope.
