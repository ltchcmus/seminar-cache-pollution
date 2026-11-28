"""Single-worker cache-aside HTTP application; caller owns policy synchronization."""
from contextlib import asynccontextmanager, contextmanager
import copy
from dataclasses import asdict, dataclass
import hashlib
import ipaddress
import threading
import time
from typing import Literal
from urllib.parse import unquote_to_bytes

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, StrictInt
import psycopg
from psycopg_pool import PoolClosed, PoolTimeout

from cachepol.db import Database, DBConfig, PayloadIntegrityError, ReadFailure, validate_key
from cachepol.payloads import payload_for_key
from cachepol.policies import create_policy

PHASES = ("warmup", "pre", "scan", "post")
HTTP_COUNTERS = ("http_successes", "http_errors", "failed_misses", "payload_integrity_errors")


@dataclass(frozen=True)
class ServiceConfig:
    policy_name: str = "lru_all"
    budget_bytes: int = 2500
    ghost_fraction: float = .10
    profile: str = "fixture"
    ablation_id: str | None = None

    def __post_init__(self):
        create_policy(self.policy_name, self.budget_bytes, self.ghost_fraction)
        if self.profile not in ("fixture", "core", "ablation"):
            raise ValueError("unknown service profile")
        if self.profile == "ablation":
            if not isinstance(self.ablation_id, str) or not self.ablation_id:
                raise ValueError("ablation requires an explicit identifier")
        elif self.ghost_fraction != .10 or self.ablation_id is not None:
            raise ValueError("nondefault fraction requires labeled ablation")


class ResetBody(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    policy_name: Literal["lru_all", "lru_twohit", "lfu_all"]
    budget_bytes: StrictInt
    ghost_fraction: float = .10
    profile: Literal["fixture", "core", "ablation"] = "fixture"
    ablation_id: str | None = None


class PhaseBody(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    phase: Literal["warmup", "pre", "scan", "post", "done"]


class ServiceError(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def error_response(status, code, message, headers=None):
    return JSONResponse(status_code=status, content=dict(error=dict(code=code, message=message)), headers=headers)


class Runtime:
    def __init__(self, database, config, policy_factory):
        self.database, self.factory = database, policy_factory
        self.condition = threading.Condition(threading.RLock())
        self.active = 0
        self.maintenance = self.closing = False
        self.generation = 0
        self._replace(config)

    def _replace(self, config, policy=None):
        self.config = config
        self.policy = policy if policy is not None else self.factory(config.policy_name, config.budget_bytes, config.ghost_fraction)
        self.phase = None
        self.phase_peak = 0
        self.history = {}
        self.opening = None
        self.http = dict.fromkeys(HTTP_COUNTERS, 0)
        self.policy._set_memory_observer(self._observe)
        self.generation += 1

    def _observe(self, resident, ghost):
        # Called only while the policy condition lock is held.
        self.phase_peak = max(self.phase_peak, resident+ghost)

    def _available(self):
        if self.closing:
            raise ServiceError(503, "shutting_down", "application is shutting down")
        if self.maintenance:
            raise ServiceError(409, "maintenance", "administrative operation in progress")

    def _idle(self):
        self._available()
        if self.active:
            raise ServiceError(409, "requests_active", "control requires no active item requests")

    @contextmanager
    def request(self, key):
        with self.condition:
            self._available()
            if self.phase == "done":
                raise ServiceError(409, "run_finished", "reset before another run")
            self.active += 1
            try:
                policy, lookup = self.policy, self.policy.lookup(key)
            except BaseException:
                self.active -= 1
                self.condition.notify_all()
                raise
        try:
            yield policy, lookup
        finally:
            with self.condition:
                self.active -= 1
                self.condition.notify_all()

    def stats(self):
        with self.condition:
            return dict(schema_version=2, contract_version=2, **self.policy.snapshot(),
                        **self.database.counters(), **self.http, config=asdict(self.config),
                        generation=self.generation, active_requests=self.active, closing=self.closing,
                        maintenance=self.maintenance, phase=self.phase, phase_peak_logical_bytes=self.phase_peak,
                        phase_history=copy.deepcopy(self.history),
                        latency_ms=None, latency_p95_ms=None,
                        unavailable_reasons=dict(latency_ms="End-to-end timing belongs to the S5 client.",
                                                 latency_p95_ms="No latency distribution collected by this service."))

    def reset(self, config):
        # Construct before mutation; invalid configuration never destroys state.
        candidate = self.factory(config.policy_name, config.budget_bytes, config.ghost_fraction)
        with self.condition:
            self._idle()
            self.policy._set_memory_observer(None)
            self.database.reset_counters()
            self._replace(config, candidate)
            return self.stats()

    def phase_control(self, name):
        with self.condition:
            self._idle()
            expected = "warmup" if self.phase is None else ("done" if self.phase == "post" else
                       PHASES[PHASES.index(self.phase)+1] if self.phase in PHASES else None)
            if name != expected or (self.phase is None and self.policy._metrics()["requests"]):
                raise ServiceError(409, "phase_order", "phases must begin before requests and advance in order")
            current = dict(policy=self.policy.snapshot(), database=self.database.counters(), service=dict(self.http))
            if self.phase is not None:
                self.history[self.phase] = dict(opening_snapshot=self.opening["policy"],
                                               closing_snapshot=current["policy"],
                                               policy_deltas={k: current["policy"][k]-self.opening["policy"][k]
                                                              for k in self.http_policy_counters()},
                                               database_deltas={k: v-self.opening["database"][k] for k, v in current["database"].items()},
                                               service_deltas={k: v-self.opening["service"][k] for k, v in current["service"].items()},
                                               peak_logical_bytes=self.phase_peak)
            self.phase, self.opening = name, current
            self.phase_peak = current["policy"]["resident_bytes"]+current["policy"]["ghost_bytes"]
            # Return boundary evidence without a second full key snapshot.
            return dict(phase=name, generation=self.generation, boundary_snapshot=current["policy"],
                        phase_history=copy.deepcopy(self.history))

    def http_policy_counters(self):
        return tuple(k for k in self.policy._metrics() if k not in (
            "resident_bytes", "ghost_bytes", "peak_logical_bytes", "unused_ghost_reserve_bytes"))

    def prewarm(self):
        with self.condition:
            self._idle()
            self.maintenance = True
        try:
            return self.database.prewarm()
        finally:
            with self.condition:
                self.maintenance = False
                self.condition.notify_all()

    def shutdown(self, timeout=10):
        with self.condition:
            self.closing = True
            if not self.condition.wait_for(lambda: not self.active and not self.maintenance, timeout=timeout):
                raise TimeoutError("active requests did not drain; database was not closed")
            self.policy._set_memory_observer(None)
        self.database.close()

    def get(self, key):
        started = time.perf_counter_ns()
        with self.request(key) as (policy, lookup):
            query_ms = None
            attempted = select_ok = False
            status, code, message = 200, None, None
            payload = lookup.value
            try:
                if not lookup.hit:
                    row = self.database.read(key)  # no policy lock held during pool wait / SQL
                    query_ms, payload = row.query_ms, row.payload
                    attempted = select_ok = True
                    if payload is None:
                        status, code, message = 404, "missing_key", "key is not present in the database"
                if status == 200:
                    if not isinstance(payload, bytes) or payload != payload_for_key(key):
                        raise PayloadIntegrityError("payload integrity failure")
                    if not lookup.hit:
                        with self.condition:
                            policy.complete_miss(key, payload)
            except ReadFailure as error:
                query_ms = error.query_ms
                attempted, select_ok = error.attempted, error.select_ok
                status, code, message = 503, "database_"+error.kind, "database read failed"
            except PayloadIntegrityError as error:
                attempted, select_ok = attempted or error.attempted, select_ok or error.select_ok
                if query_ms is None:
                    query_ms = error.query_ms
                status, code, message = 502, "payload_integrity", "database/cache payload integrity check failed"
                with self.condition:
                    self.http["payload_integrity_errors"] += 1
            with self.condition:
                self.http["http_successes" if status == 200 else "http_errors"] += 1
                if status != 200 and not lookup.hit:
                    self.http["failed_misses"] += 1
            service_ms = (time.perf_counter_ns()-started)/1e6
            headers = {"X-Cache": "HIT" if lookup.hit else "MISS", "X-Service-Ms": str(service_ms),
                       "X-DB-Select-Attempted": str(int(attempted)), "X-DB-Select-Ok": str(int(select_ok))}
            if query_ms is not None:
                headers["X-DB-Query-Ms"] = str(query_ms)
            if status != 200:
                return error_response(status, code, message, headers)
            headers["X-Payload-SHA256"] = hashlib.sha256(payload).hexdigest()
            return Response(payload, media_type="application/octet-stream", headers=headers)


def create_app(config=None, *, database=None, policy_factory=create_policy):
    config = ServiceConfig() if config is None else config
    database = Database(DBConfig.from_env()) if database is None else database
    runtime = Runtime(database, config, policy_factory)

    @asynccontextmanager
    async def lifespan(app):
        try:
            database.open()
        except BaseException:
            database.close()
            raise
        try:
            yield
        finally:
            runtime.shutdown()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.runtime = runtime

    @app.exception_handler(ServiceError)
    async def service_error(request, error):
        return error_response(error.status, error.code, error.message)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, error):
        return error_response(422, "invalid_request", "request parameters do not match the API")

    def local_control(request: Request):
        try:
            allowed = request.client is not None and ipaddress.ip_address(request.client.host).is_loopback
        except ValueError:
            allowed = False
        if not allowed:
            raise ServiceError(403, "local_control_only", "controls require a direct loopback connection")

    @app.get("/items/{key:path}")
    def item(key: str, request: Request):
        try:
            validate_key(key)
            raw = request.scope.get("raw_path", b"").split(b"?", 1)[0]
            if raw:
                if not raw.startswith(b"/items/"):
                    raise ValueError("noncanonical endpoint prefix")
                # Raw path is authoritative: decode exactly once. Some in-process
                # test transports double-decode scope['path']; never inherit that.
                key = unquote_to_bytes(raw[len(b"/items/"):]).decode("utf-8", errors="strict")
                validate_key(key)
        except (ValueError, UnicodeError):
            raise ServiceError(422, "invalid_key", "key is not valid supported UTF-8 text") from None
        return runtime.get(key)

    @app.get("/health")
    def health():
        try:
            ok = database.health()
        except (psycopg.Error, PoolTimeout, PoolClosed, ReadFailure):
            ok = False
        return JSONResponse(dict(status="ok" if ok else "unavailable"), status_code=200 if ok else 503)

    @app.get("/stats", dependencies=[Depends(local_control)])
    def stats():
        return runtime.stats()

    @app.post("/reset", dependencies=[Depends(local_control)])
    def reset(body: ResetBody):
        try:
            effective = ServiceConfig(**body.model_dump())
        except (ValueError, TypeError):
            raise ServiceError(422, "invalid_configuration", "invalid policy configuration") from None
        return runtime.reset(effective)

    @app.post("/phase", dependencies=[Depends(local_control)])
    def phase(body: PhaseBody):
        return runtime.phase_control(body.phase)

    @app.post("/prewarm", dependencies=[Depends(local_control)])
    def prewarm():
        try:
            return runtime.prewarm()
        except (psycopg.Error, PoolTimeout, PoolClosed, ReadFailure):
            raise ServiceError(503, "prewarm_failed", "database prewarm failed") from None

    return app
