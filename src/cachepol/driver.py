"""Serial real HTTP replay; frozen v2 records, explicit failed-attempt evidence."""
import asyncio
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import time
from urllib.parse import quote

import httpx
import psutil

from cachepol.contracts import validate_record
from cachepol.db import Database, DBConfig
from cachepol.evidence import jsonl_writer, seal, verify
from cachepol.execution import Attempt, context, environment, utc
from cachepol.hosting import local_service, statement_evidence
from cachepol.payloads import payload_for_key
from cachepol.seeding import seed_items
from cachepol.simulator import (PHASES, COUNTERS, _read_requests, _validate_scenario,
                                _input_provenance, _retention, _check_scalars)
from cachepol.storage import write_json

HTTP_CONFIG = dict(concurrency=1, max_connections=1, max_keepalive_connections=1,
                   keepalive_expiry_s=30, connect_timeout_s=3, read_timeout_s=10,
                   write_timeout_s=10, pool_timeout_s=3, request_deadline_s=10,
                   retries=0, redirects=False, http2=False, trust_env=False)
SNAPSHOT_FIELDS = (*COUNTERS, "resident_bytes", "ghost_bytes", "peak_logical_bytes",
                   "unused_ghost_reserve_bytes", "resident_keys", "ghost_keys")


class ReplayFailure(RuntimeError):
    pass


def http_client(url):
    limits = httpx.Limits(max_connections=1, max_keepalive_connections=1, keepalive_expiry=30)
    return httpx.AsyncClient(base_url=url, transport=httpx.AsyncHTTPTransport(retries=0, limits=limits),
                             timeout=httpx.Timeout(connect=3, read=10, write=10, pool=3),
                             follow_redirects=False, trust_env=False, http2=False)


async def _dispatch(client, row):
    url = "/items/"+quote(row.key, safe="")
    expected = payload_for_key(row.key, row.size_bytes)
    expected_sha = hashlib.sha256(expected).hexdigest()
    reasons = dict(policy_cpu_ns="Not measured per request.")
    status = hit = attempted = select_ok = service_ms = query_ms = actual_sha = None
    valid = False
    errors = []
    started = time.perf_counter_ns()
    try:
        async with asyncio.timeout(HTTP_CONFIG["request_deadline_s"]):
            async with client.stream("GET", url) as response:
                status = response.status_code
                body = await response.aread()
                actual_sha = hashlib.sha256(body).hexdigest()
                valid = body == expected
                token = response.headers.get("X-Cache")
                hit = token == "HIT" if token in ("HIT", "MISS") else None
                if hit is None:
                    errors.append("invalid_X_Cache")
                for header, target in (("X-DB-Select-Attempted", "attempted"), ("X-DB-Select-Ok", "ok")):
                    token = response.headers.get(header)
                    value = token == "1" if token in ("0", "1") else None
                    if target == "attempted": attempted = value
                    else: select_ok = value
                    if value is None: errors.append("missing_SQL_header")
                values = []
                for header in ("X-Service-Ms", "X-DB-Query-Ms"):
                    value = response.headers.get(header)
                    if value is not None:
                        value = float(value)
                        if not math.isfinite(value) or value < 0:
                            raise ValueError("invalid timing header")
                    values.append(value)
                service_ms, query_ms = values
                if status != 200: errors.append(f"HTTP_{status}")
                if not valid: errors.append("payload_integrity")
                if status == 200 and (attempted != (not hit) or select_ok != (not hit)):
                    errors.append("successful_request_SQL_header_mismatch")
                declared = response.headers.get("X-Payload-SHA256")
                if declared is not None and declared != actual_sha:
                    errors.append("payload_header_integrity")
    except (TimeoutError, httpx.TimeoutException):
        errors.append("timeout")
    except httpx.RequestError:
        errors.append("network_error")
    except (asyncio.CancelledError, KeyboardInterrupt):
        errors.append("interrupted")
    except ValueError:
        errors.append("invalid_response_metadata")
    ended = time.perf_counter_ns()  # content/integrity handling included; no serialization/disk
    for key, value in (("status", status), ("hit", hit), ("db_select_attempted", attempted),
                       ("db_select_ok", select_ok), ("service_ms", service_ms), ("db_query_ms", query_ms)):
        if value is None:
            reasons[key] = "Unavailable from terminal response or not applicable."
    record = dict(seq=row.seq, phase=row.phase, key=row.key, size_bytes=row.size_bytes, is_scan=row.is_scan,
                  hit=hit, db_select_attempted=attempted, db_select_ok=select_ok, status=status,
                  scheduled_ns=started, start_ns=started, end_ns=ended, latency_ms=(ended-started)/1e6,
                  http_roundtrip_ms=(ended-started)/1e6, service_ms=service_ms, db_query_ms=query_ms,
                  policy_cpu_ns=None, unavailable_reasons=reasons)
    detail = dict(seq=row.seq, phase=row.phase, expected_size_bytes=row.size_bytes,
                  expected_payload_sha256=expected_sha, actual_payload_sha256=actual_sha,
                  payload_integrity_ok=valid, success=not errors, errors=errors)
    return record, detail


async def _control(client, method, path, body=None):
    async with asyncio.timeout(15):
        response = await client.request(method, path, json=body)
    if response.status_code != 200:
        raise ReplayFailure(f"administrative control failed: {path}, status {response.status_code}")
    return response.json()


def _resources(process):
    if process is None:
        return None, None
    times = process.cpu_times()
    return times.user+times.system, process.memory_info().rss


def _percentile(values, q):
    return sorted(values)[math.ceil(q*len(values))-1] if values else None


async def _replay_db(scenario, rows, policy, repeat, client, folder, sql_probe, *, process=None, matched_control=None, fixture_only=False):
    """Same replay engine for public DB descriptors and explicit tiny smoke adapter."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    config = dict(policy_name=policy, budget_bytes=scenario["budget_bytes"], ghost_fraction=scenario["ghost_fraction"],
                  profile="fixture" if fixture_only else scenario["profile"], ablation_id=scenario.get("ablation_id"))
    health = await _control(client, "GET", "/health")
    reset = await _control(client, "POST", "/reset", config)
    prewarm = await _control(client, "POST", "/prewarm")
    empty = await _control(client, "GET", "/stats")
    if (empty["config"] != config or empty["requests"] or empty["resident_keys"] or empty["ghost_keys"]
            or empty["db_select_attempts"] or empty["db_select_ok"] or empty["active_requests"]):
        raise ReplayFailure("reset/prewarm initial state invariant failed")
    lifecycle = dict(health=health, reset=reset, prewarm=prewarm, empty_after_prewarm=empty,
                     http_configuration=HTTP_CONFIG, reset_generation=empty["generation"])
    write_json(folder/"lifecycle.json", lifecycle)
    snapshots = dict(initial={k: empty[k] for k in SNAPSHOT_FIELDS})
    summaries, observations, sql_evidence, boundaries = {}, [], {}, {}
    hot_frequency = Counter(row.key for row in rows if row.phase == "pre")
    hot_keys = sorted(hot_frequency, key=lambda k: (-hot_frequency[k], k))[:max(1, math.ceil(len(hot_frequency)*.01))]
    del hot_frequency
    cursor = 0
    first_ns = last_ns = None
    await _control(client, "POST", "/phase", dict(phase="warmup"))
    with jsonl_writer(folder/"requests.jsonl.gz") as log, jsonl_writer(folder/"outcomes.jsonl.gz") as outcomes:
        for phase_index, phase in enumerate(PHASES):
            before_sql = sql_probe()
            before_cpu, initial_rss = _resources(process)
            rss = [initial_rss] if initial_rss is not None else []
            records, latencies = [], []
            window_hits = window_count = 0
            for offset in range(scenario["phase_lengths"][phase]):
                row = rows[cursor]
                if row.seq != cursor or row.phase != phase:
                    raise ReplayFailure("phase order/sequence mismatch")
                record, outcome = await _dispatch(client, row)
                if offset == 0:
                    validate_record("request", record)
                    start_ns = record["start_ns"]
                if first_ns is None: first_ns = record["start_ns"]
                last_ns = record["end_ns"]
                log(record)
                outcomes(outcome)
                cursor += 1
                if not outcome["success"]:
                    write_json(folder/"progress.json", dict(issued_requests=cursor, planned_requests=len(rows),
                               current_phase=phase, phase_summaries=summaries, last_outcome=outcome, status="failed"))
                    if "interrupted" in outcome["errors"]:
                        raise KeyboardInterrupt
                    raise ReplayFailure("terminal workload failure; preserved evidence, no retries or further dispatch")
                records.append(record)
                latencies.append(record["latency_ms"])
                if phase == "post":
                    window_hits += int(record["hit"])
                    window_count += 1
                    if window_count == scenario["recovery_window"] or offset+1 == scenario["phase_lengths"][phase]:
                        observations.append(dict(window_index=len(observations), start_offset=offset+1-window_count,
                                                 end_offset_exclusive=offset+1, request_count=window_count, hits=window_hits,
                                                 misses=window_count-window_hits, hit_rate=window_hits/window_count,
                                                 complete=window_count == scenario["recovery_window"]))
                        window_hits = window_count = 0
                if (offset+1) % 1000 == 0 and process is not None:
                    rss.append(process.memory_info().rss)
            after_cpu, final_rss = _resources(process)
            if final_rss is not None: rss.append(final_rss)
            next_phase = PHASES[phase_index+1] if phase_index < 3 else "done"
            boundary = await _control(client, "POST", "/phase", dict(phase=next_phase))
            history = boundary["phase_history"][phase]
            snapshot = boundary["boundary_snapshot"]
            validate_record("snapshot", snapshot)
            reserve = scenario["ghost_reserve_bytes"] if policy == "lru_twohit" else 0
            _check_scalars(snapshot, scenario["budget_bytes"], reserve)
            d, db = history["policy_deltas"], history["database_deltas"]
            hits = sum(int(r["hit"]) for r in records)
            n = len(records)
            after_sql = sql_probe()
            if (d["requests"] != n or d["hits"] != hits or d["misses"] != n-hits
                    or db["db_select_attempts"] != n-hits or db["db_select_ok"] != n-hits
                    or db["db_errors"] or d["completed_misses"] != n-hits or d["duplicate_completions"]
                    or after_sql["calls"]-before_sql["calls"] != db["db_select_ok"]):
                write_json(folder/"counter_failure.json", dict(phase=phase, service=history, sql_before=before_sql, sql_after=after_sql))
                raise ReplayFailure("driver/service/PostgreSQL counter mismatch")
            reasons = dict(modeled_backend_reads="Real HTTP/PostgreSQL run; not a modeled metric.")
            if not rss: reasons["peak_rss_bytes"] = "API process sampling unavailable."
            if before_cpu is None: reasons["cpu_s"] = "API process CPU sampling unavailable."
            summary = dict(request_count=n, successes=n, errors=0, hits=hits, misses=n-hits,
                           requested_bytes=sum(r["size_bytes"] for r in records),
                           hit_bytes=sum(r["size_bytes"] for r in records if r["hit"]),
                           db_select_attempts=db["db_select_attempts"], db_select_ok=db["db_select_ok"], modeled_backend_reads=None,
                           admissions=d["admissions"], rejects=d["admission_rejects"],
                           resident_evictions=d["evictions"], evicted_bytes=d["evicted_bytes"],
                           ghost_evictions=d["ghost_evictions"], ghost_evicted_bytes=d["ghost_evicted_bytes"],
                           duplicate_completions=d["duplicate_completions"],
                           **{k: d[k] for k in COUNTERS if k.startswith("admission_rejects_")},
                           peak_logical_bytes=history["peak_logical_bytes"], peak_rss_bytes=max(rss) if rss else None,
                           cpu_s=after_cpu-before_cpu if before_cpu is not None else None,
                           wall_start_ns=start_ns, wall_end_ns=last_ns, duration_s=(last_ns-start_ns)/1e9,
                           latency_p50_ms=_percentile(latencies, .5), latency_p95_ms=_percentile(latencies, .95),
                           latency_p99_ms=_percentile(latencies, .99), unavailable_reasons=reasons)
            validate_record("phase_summary", summary)
            summaries[phase], snapshots["after_"+phase], boundaries[phase] = summary, snapshot, history
            sql_evidence[phase] = dict(before=before_sql, after=after_sql, calls_delta=after_sql["calls"]-before_sql["calls"])
    final = await _control(client, "GET", "/stats")
    if final["generation"] != reset["generation"] or final["config"] != config or final["active_requests"]:
        raise ReplayFailure("service configuration/generation changed during run")
    windows = dict(schema_version=2, observation_only=True, scenario_id=scenario["scenario_id"], policy=policy, repeat=repeat,
                   window_size=scenario["recovery_window"], post_requests=scenario["phase_lengths"]["post"],
                   matched_control={**matched_control, "repeat": repeat} if matched_control else None,
                   unavailable_reasons=dict(recovery="Pending matched-control analysis at S6."), windows=observations)
    totals = {}
    for label, phases in (("all", PHASES), ("measured", PHASES[1:])):
        totals[label] = {k: sum(summaries[p][k] for p in phases) for k in ("request_count", "successes", "errors", "hits", "misses", "requested_bytes", "hit_bytes", "db_select_attempts", "db_select_ok")}
        x = totals[label]
        duration = sum(summaries[p]["duration_s"] for p in phases)
        x.update(hit_rate_pct=100*x["hits"]/x["request_count"], byte_hit_rate_pct=100*x["hit_bytes"]/x["requested_bytes"],
                 db_select_attempts_per_1000=1000*x["db_select_attempts"]/x["request_count"],
                 throughput_rps=x["successes"]/duration if duration > 0 else None,
                 unavailable_reasons={} if duration > 0 else dict(throughput_rps="Nonpositive duration."))
    metrics = dict(totals=totals, hot_set=_retention(hot_keys, snapshots))
    for name, value in (("snapshots", snapshots), ("windows", windows), ("metrics", metrics),
                        ("service_boundaries", boundaries), ("sql", sql_evidence)):
        write_json(folder/f"{name}.json", value)
    return dict(phase_summaries=summaries, wall_s=(last_ns-first_ns)/1e9,
                measured_wall_s=sum(summaries[p]["duration_s"] for p in PHASES[1:]), metrics=metrics)


def run(scenario: dict, workload_path: Path, policy_name: str, repeat: int, output_dir: Path) -> dict:
    _validate_scenario(scenario, policy_name, repeat, layer="db")
    rows = _read_requests(Path(workload_path), scenario)
    provenance, matched = _input_provenance(scenario, workload_path)
    if provenance["status"] != "linked_S2_manifest_and_index":
        raise ValueError("real DB run requires linked S2 provenance")
    data_root = Path(workload_path).resolve()
    for _ in Path(scenario["workload_path"]).parts: data_root = data_root.parent
    items, receipts = seed_items(data_root)
    run_id = f"{scenario['scenario_id']}/{policy_name}/run_{repeat}"
    ctx = context(output_dir, run_id)
    env = environment()
    with Attempt(output_dir, "db", scenario["scenario_id"], policy_name, repeat) as attempt:
        started = utc()
        admin = Database(DBConfig.from_env())
        try:
            admin.open()
            admin.initialize()
            if not admin.health(): raise ReplayFailure("PostgreSQL health failed")
            seed = admin.seed(items)  # idempotent, verifies all bytes; no workload counters
            with admin.pool.connection() as conn:
                pg_version = conn.execute("SELECT version()").fetchone()[0]
            write_json(attempt.folder/"database_setup.json", dict(seed=seed, workloads=receipts, postgres_version=pg_version))
            with local_service() as (url, pid):
                async def execute():
                    async with http_client(url) as client:
                        return await _replay_db(scenario, rows, policy_name, repeat, client, attempt.folder,
                                                lambda: statement_evidence(admin), process=psutil.Process(pid), matched_control=matched)
                replay = asyncio.run(execute())
        finally:
            admin.close()
        seal(attempt.folder)
        verify(attempt.folder)
        bundle = f"{attempt.relative}/run_{repeat}"
        system = dict(**env, **ctx, ended_utc=utc(), input_provenance=provenance, postgres_version=pg_version,
                      evidence_class="OFFICIAL" if ctx["purpose"] == "official" else "DEVELOPMENT_ONLY",
                      http_configuration=HTTP_CONFIG, api_process_measurements="RSS sampled per boundary/every1000; CPU user+system phase delta",
                      db_process_cpu_s=None, unavailable_reasons=dict(db_process_cpu_s="Not instrumented separately."),
                      sidecars={name: f"{bundle}/{name}.json" for name in ("storage", "snapshots", "metrics", "sql", "service_boundaries", "lifecycle", "database_setup")})
        summary = dict(schema_version=2, contract_version=2, fixture_only=False, scenario_id=scenario["scenario_id"], layer="db",
                       policy=policy_name, repeat=repeat, status="ok", seed=scenario["seed"], workload_sha256=scenario["workload_sha256"],
                       config_sha256=scenario["config_sha256"], commit=env["commit"], started_utc=started, wall_s=replay["wall_s"],
                       measured_wall_s=replay["measured_wall_s"], budget_bytes=scenario["budget_bytes"], actual_scan_fraction=scenario["actual_scan_fraction"],
                       concurrency=1, offered_rps=None, scenario=scenario, phase_summaries=replay["phase_summaries"], recovery=None,
                       request_log=f"{bundle}/requests.jsonl.gz", window_log=f"{bundle}/windows.json", system_measurements=system,
                       error_messages=[], unavailable_reasons=dict(recovery="Pending matched-control analysis at S6."))
        validate_record("run", summary)
        attempt.complete(summary)
        return summary
