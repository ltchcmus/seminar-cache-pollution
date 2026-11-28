"""Actual PostgreSQL I/O. Administrative SQL never changes workload counters."""
from dataclasses import dataclass, field
import hashlib
import math
import os
from pathlib import Path
import threading
import time

import psycopg
from psycopg.conninfo import make_conninfo
from psycopg_pool import ConnectionPool, PoolClosed, PoolTimeout

from cachepol.payloads import payload_for_key

READ_SQL = "SELECT payload FROM items WHERE key=%s"
DB_COUNTERS = ("db_select_attempts", "db_select_ok", "db_errors", "connection_errors", "query_errors", "missing_rows")


def local_environment(path=Path(".env")):
    """Read the two documented local settings, with real environment precedence."""
    result = dict(os.environ)
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            key, separator, value = line.partition("=")
            if not separator or key not in ("CACHEPOL_DB_PASSWORD", "CACHEPOL_DB_PORT"):
                raise ValueError("unsupported local environment setting")
            result.setdefault(key, value)
    return result


@dataclass(frozen=True)
class DBConfig:
    password: str = field(repr=False)
    host: str = "127.0.0.1"
    port: int = 55434
    dbname: str = "cachepol"
    user: str = "cachepol"
    pool_size: int = 2
    timeout_s: float = 3.0

    def __post_init__(self):
        if not self.password or self.password == "replace-with-generated-local-value":
            raise ValueError("a local database password must be configured")
        if type(self.port) is not int or not 1 <= self.port <= 65535:
            raise ValueError("invalid database port")
        if type(self.pool_size) is not int or not 1 <= self.pool_size <= 32:
            raise ValueError("invalid fixed pool size")
        if isinstance(self.timeout_s, bool) or not math.isfinite(self.timeout_s) or self.timeout_s <= 0:
            raise ValueError("invalid database timeout")
        if not all(isinstance(x, str) and x and "\x00" not in x for x in (self.host, self.dbname, self.user, self.password)):
            raise ValueError("invalid connection setting")

    @classmethod
    def from_env(cls, environment=None):
        env = local_environment() if environment is None else environment
        return cls(password=env.get("CACHEPOL_DB_PASSWORD", ""), port=int(env.get("CACHEPOL_DB_PORT", "55434")))

    def conninfo(self):
        return make_conninfo(host=self.host, port=self.port, dbname=self.dbname, user=self.user,
                             password=self.password, connect_timeout=max(1, math.ceil(self.timeout_s)),
                             application_name="cachepol-service", options="-c statement_timeout=3000")


@dataclass(frozen=True)
class Read:
    payload: bytes | None
    query_ms: float


class ReadFailure(RuntimeError):
    def __init__(self, kind, query_ms=None, *, attempted=None, select_ok=False):
        super().__init__("database read failed")  # never expose DSN, SQL values or credentials
        self.kind, self.query_ms = kind, query_ms
        self.attempted = kind == "query" if attempted is None else attempted
        self.select_ok = select_ok


class PayloadIntegrityError(RuntimeError):
    def __init__(self, message, *, query_ms=None, attempted=False, select_ok=False):
        super().__init__(message)
        self.query_ms, self.attempted, self.select_ok = query_ms, attempted, select_ok


def validate_key(key):
    if not isinstance(key, str) or not key or "\x00" in key:
        raise ValueError("key must be nonempty text without NUL")
    try:
        size = len(key.encode("utf-8"))
    except UnicodeError as error:
        raise ValueError("key must be valid UTF-8") from error
    if size > 1024:
        raise ValueError("key exceeds supported 1024 UTF-8 bytes")


class Database:
    def __init__(self, config: DBConfig, *, pool_factory=ConnectionPool):
        self.config = config
        self.pool = pool_factory(config.conninfo(), min_size=config.pool_size, max_size=config.pool_size,
                                 open=False, timeout=config.timeout_s, num_workers=1,
                                 kwargs=dict(autocommit=True, prepare_threshold=None))
        self._lock = threading.Lock()
        self._counts = dict.fromkeys(DB_COUNTERS, 0)

    def open(self):
        self.pool.open(wait=True, timeout=self.config.timeout_s)

    def close(self):
        self.pool.close()

    def counters(self):
        with self._lock:
            return dict(self._counts)

    def reset_counters(self):
        # Caller must own the service lifecycle barrier (no active requests).
        with self._lock:
            self._counts = dict.fromkeys(DB_COUNTERS, 0)

    def _increment(self, **values):
        with self._lock:
            for key, value in values.items():
                self._counts[key] += value

    def read(self, key):
        validate_key(key)
        attempted = select_ok = False
        elapsed = None
        try:
            with self.pool.connection() as conn:
                started = time.perf_counter_ns()
                self._increment(db_select_attempts=1)
                attempted = True
                try:
                    row = conn.execute(READ_SQL, (key,)).fetchone()
                except psycopg.Error as error:
                    elapsed = (time.perf_counter_ns()-started)/1e6
                    self._increment(db_errors=1, query_errors=1)
                    raise ReadFailure("query", elapsed) from error
                elapsed = (time.perf_counter_ns()-started)/1e6
                self._increment(db_select_ok=1, missing_rows=int(row is None))
                select_ok = True
                if row is None:
                    return Read(None, elapsed)
                if not isinstance(row[0], (bytes, memoryview)):
                    raise PayloadIntegrityError("database payload is not binary", query_ms=elapsed, attempted=True, select_ok=True)
                return Read(bytes(row[0]), elapsed)
        except (ReadFailure, PayloadIntegrityError):
            raise
        except (psycopg.Error, PoolTimeout, PoolClosed) as error:
            self._increment(db_errors=1, connection_errors=1)
            raise ReadFailure("connection", elapsed, attempted=attempted, select_ok=select_ok) from error

    def health(self):
        with self.pool.connection() as conn:
            return conn.execute("SELECT 1").fetchone() == (1,)

    def initialize(self, *, qa_statements=True):
        with self.pool.connection() as conn:
            with conn.transaction():
                conn.execute("CREATE TABLE IF NOT EXISTS items (key text PRIMARY KEY, payload bytea NOT NULL CHECK (octet_length(payload)>0))")
                if qa_statements:
                    conn.execute("CREATE EXTENSION IF NOT EXISTS pg_stat_statements")

    def seed(self, items):
        for key, value in items.items():
            validate_key(key)
            if not isinstance(value, bytes) or not value or value != payload_for_key(key, len(value)):
                raise PayloadIntegrityError("seed payload violates deterministic specification")
        with self.pool.connection() as conn:
            with conn.transaction():
                conn.execute("CREATE TEMP TABLE seed_input (key text PRIMARY KEY, payload bytea NOT NULL) ON COMMIT DROP")
                with conn.cursor() as cursor:
                    with cursor.copy("COPY seed_input (key,payload) FROM STDIN") as copy:
                        for key in sorted(items):
                            copy.write_row((key, items[key]))
                inserted = conn.execute("INSERT INTO items (key,payload) SELECT key,payload FROM seed_input ON CONFLICT (key) DO NOTHING").rowcount
                mismatch = conn.execute("SELECT s.key FROM seed_input s LEFT JOIN items i ON i.key=s.key WHERE i.key IS NULL OR i.payload<>s.payload LIMIT 1").fetchone()
                if mismatch is not None:
                    raise PayloadIntegrityError("existing database content conflicts with seed; transaction rolled back")
                total = conn.execute("SELECT count(*) FROM items").fetchone()[0]
        return dict(requested_keys=len(items), inserted_rows=inserted, verified_rows=len(items), total_rows=total)

    def prewarm(self):
        count = size = 0
        digest = hashlib.sha256()
        with self.pool.connection() as conn:
            with conn.transaction():
                with conn.cursor(name="cachepol_prewarm") as cursor:
                    cursor.execute('SELECT key,payload FROM items ORDER BY key COLLATE "C"')
                    for key, payload in cursor:
                        key_bytes, value = key.encode("utf-8"), bytes(payload)
                        digest.update(len(key_bytes).to_bytes(8, "big")+key_bytes+len(value).to_bytes(8, "big")+value)
                        count += 1
                        size += len(value)
        return dict(rows=count, payload_bytes=size, content_sha256=digest.hexdigest(), cache_state="unchanged")
