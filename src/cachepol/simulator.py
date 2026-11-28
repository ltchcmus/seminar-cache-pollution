"""Sequential cache trace replay with development-only, immutable raw evidence.

Reads workload CSV directly. No trace parser, workload generator, DB, HTTP or
measurement CLI import. Matched-control recovery is deliberately deferred.
"""
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
import gzip
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
import time

import psutil

from cachepol.contracts import validate_descriptor, validate_record
from cachepol.payloads import payload_for_key
from cachepol.policies import create_policy
from cachepol.storage import canonical_json, rooted, sha256_file, write_json
from cachepol.evidence import seal, verify
from cachepol.execution import context as execution_context, utc

PHASES = ("warmup", "pre", "scan", "post")
FIELDS = ("seq", "phase", "key", "size_bytes", "is_scan", "source_seq")
COUNTERS = ("requests", "hits", "misses", "completed_misses", "admissions", "admission_rejects",
            "admission_rejects_first_touch", "admission_rejects_oversized_resident",
            "admission_rejects_oversized_ghost", "duplicate_completions", "evictions", "evicted_bytes",
            "ghost_evictions", "ghost_evicted_bytes")
NULL_REQUEST = ("db_select_attempted", "db_select_ok", "status", "scheduled_ns", "start_ns", "end_ns",
                "latency_ms", "http_roundtrip_ms", "service_ms", "db_query_ms", "policy_cpu_ns")
REQUEST_REASON = "Not measured/applicable in sequential simulation; no real DB/HTTP or per-request CPU timing."
NULL_PHASE = ("db_select_attempts", "db_select_ok", "latency_p50_ms", "latency_p95_ms", "latency_p99_ms")


@dataclass(frozen=True, slots=True)
class _Request:
    seq: int
    phase: str
    key: str
    size_bytes: int
    is_scan: int


def _check_scalars(state, budget, ghost_limit):
    if any(type(state[k]) is not int or state[k] < 0 for k in COUNTERS):
        raise ValueError("negative or invalid policy counter")
    if state["requests"] != state["hits"]+state["misses"]:
        raise ValueError("request counter identity failed")
    if state["completed_misses"] != state["admissions"]+state["admission_rejects"]+state["duplicate_completions"]:
        raise ValueError("completion counter identity failed")
    if state["admission_rejects"] != sum(state["admission_rejects_"+k]
                                        for k in ("first_touch", "oversized_resident", "oversized_ghost")):
        raise ValueError("rejection reason identity failed")
    rb, gb = state["resident_bytes"], state["ghost_bytes"]
    if not (0 <= rb <= budget-ghost_limit and 0 <= gb <= ghost_limit
            and rb+gb <= state["peak_logical_bytes"] <= budget):
        raise ValueError("logical memory invariant failed")


def _rates(requests, hits, requested_bytes, hit_bytes, misses):
    result, reasons = {}, {}
    for key, numerator, denominator, factor in (
            ("hit_rate_pct", hits, requests, 100), ("byte_hit_rate_pct", hit_bytes, requested_bytes, 100),
            ("modeled_backend_reads_per_1000", misses, requests, 1000)):
        result[key] = factor*numerator/denominator if denominator else None
        if not denominator:
            reasons[key] = "zero denominator"
    result["unavailable_reasons"] = reasons
    return result


def _fingerprint(values):
    return hashlib.sha256(json.dumps(values, separators=(",", ":")).encode("ascii")).hexdigest()


def _read_requests(path: Path, scenario: dict, *, fixture: bool = False) -> list[_Request]:
    lengths = scenario["phase_lengths"]
    if set(lengths) != set(PHASES) or any(type(lengths[p]) is not int or lengths[p] <= 0 for p in PHASES):
        raise ValueError("four positive phase lengths required")
    expected, phase_by_seq = sum(lengths.values()), []
    for phase in PHASES:
        phase_by_seq.extend([phase]*lengths[phase])
    result, offsets, sizes, generated = [], [], {}, set()
    scan_start = lengths["warmup"]+lengths["pre"]
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        header = stream.readline()
        digest.update(header)
        if header != (",".join(FIELDS)+"\n").encode("ascii"):
            raise ValueError("noncanonical workload header")
        for raw in stream:
            digest.update(raw)
            if len(result) >= expected or not raw.endswith(b"\n") or b"\r" in raw:
                raise ValueError("incorrect request count or noncanonical CSV newline")
            try:
                fields = next(csv.reader([raw.decode("utf-8")], strict=True))
                if len(fields) != len(FIELDS):
                    raise ValueError("workload column count")
                seq, phase, key, size, is_scan, source_seq = fields
                i = len(result)
                if seq != str(i) or phase != phase_by_seq[i] or not key:
                    raise ValueError("request ID, key or phase boundary invalid")
                size_int = int(size)
                if size != str(size_int) or size_int <= 0 or is_scan not in ("0", "1"):
                    raise ValueError("payload or scan flag invalid")
                if key in sizes and sizes[key] != size_int:
                    raise ValueError("immutable key changed payload size")
                sizes[key] = size_int
                if is_scan == "1":
                    if phase != "scan" or source_seq != "" or key in generated:
                        raise ValueError("invalid generated request")
                    generated.add(key)
                    offsets.append(i-scan_start)
                elif source_seq != seq:
                    raise ValueError("source_seq must reference normalized request sequence")
                if not fixture:
                    if size_int != 1024:
                        raise ValueError("core payload must be 1024 bytes")
                    if is_scan == "1":
                        required = f"scan:{scenario['workload_group_id']}:{scenario['seed']}:{i-scan_start}"
                        if key != required:
                            raise ValueError("generated key namespace/offset mismatch")
                    elif not key.startswith(f"real:{scenario['trace_id']}:") or key == f"real:{scenario['trace_id']}:":
                        raise ValueError("real key namespace mismatch")
                result.append(_Request(i, phase, key, size_int, int(is_scan)))
            except (ValueError, UnicodeError, csv.Error) as error:
                raise ValueError(f"invalid workload row {len(result)+1}: {error}") from error
    if len(result) != expected or digest.hexdigest() != scenario["workload_sha256"]:
        raise ValueError("workload request count or SHA256 mismatch")
    if any(row.key in generated and not row.is_scan for row in result):
        raise ValueError("generated keys collide with base keys")
    if not fixture:
        if (len(offsets) != round(scenario["scan_fraction"]*lengths["scan"])
                or scenario["actual_scan_fraction"] != len(offsets)/lengths["scan"]
                or scenario["replacement_positions_sha256"] != _fingerprint(offsets)):
            raise ValueError("replacement counts/fingerprint mismatch")
    return result


def _validate_scenario(scenario, policy_name, repeat, *, layer="sim"):
    validate_descriptor(scenario)
    for key in ("budget_bytes", "nominal_budget_bytes", "minimum_budget_bytes", "base_working_set_bytes",
                "max_base_entry_cost_bytes", "ghost_reserve_bytes", "resident_budget_twohit_bytes",
                "recovery_window", "recovery_consecutive_windows", "recovery_censor_limit", "repeats", "seed"):
        if type(scenario[key]) is not int:
            raise ValueError(f"{key} must be an integer, not bool/float")
    if scenario["layer"] != layer:
        raise ValueError(f"runner only accepts {layer.upper()} descriptors")
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", scenario["scenario_id"])
            or scenario["workload_group_id"] != f"{scenario['trace_id']}-{layer}"):
        raise ValueError("unsafe scenario ID or incompatible workload group")
    if policy_name not in ("lru_all", "lru_twohit", "lfu_all") or policy_name not in scenario["policies"]:
        raise ValueError("policy not enabled for scenario")
    if type(repeat) is not int or not 1 <= repeat <= scenario["repeats"]:
        raise ValueError("repeat must be an integer within planned repeats")
    if type(scenario["seed"]) is not int:
        raise ValueError("seed must be an integer")
    config_path = Path(__file__).resolve().parents[2]/"measure/scenarios.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if hashlib.sha256(canonical_json(config)).hexdigest() != scenario["config_sha256"]:
        raise ValueError("effective configuration SHA256 mismatch")
    if scenario["profile"] == "core" and (scenario["capacity_fraction"] not in config["capacity_fractions"]
                                           or scenario["scan_fraction"] not in config["scan_fractions"]):
        raise ValueError("condition outside frozen core matrix")
    g, capacity = Fraction(str(scenario["ghost_fraction"])), Fraction(str(scenario["capacity_fraction"]))
    b, maximum, working = scenario["budget_bytes"], scenario["max_base_entry_cost_bytes"], scenario["base_working_set_bytes"]
    nominal = (working*capacity.numerator)//capacity.denominator
    minimum = ((16*maximum-1)*g.denominator)//(g.denominator-g.numerator)+1
    reserve = (b*g.numerator)//g.denominator
    if (scenario["nominal_budget_bytes"] != nominal or scenario["minimum_budget_bytes"] != minimum
            or b != max(nominal, minimum) or scenario["minimum_budget_adjusted"] != (b != nominal)
            or scenario["ghost_reserve_bytes"] != reserve or scenario["resident_budget_twohit_bytes"] != b-reserve):
        raise ValueError("inconsistent descriptor budget; simulator never adjusts B")
    return b


def _input_provenance(scenario, workload_path):
    relative = Path(scenario["workload_path"])
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("invalid relative workload path")
    actual = Path(workload_path).resolve()
    if tuple(actual.parts[-len(relative.parts):]) != relative.parts:
        raise ValueError("workload_path differs from descriptor path")
    root = actual
    for _ in relative.parts:
        root = root.parent
    manifest_path, index_path = root/"manifest.json", root/"scenarios.json"
    if not manifest_path.exists() and not index_path.exists():
        return {"status": "descriptor_and_CSV_integrity_only"}, None
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    index = json.loads(index_path.read_text(encoding="utf-8"))
    indexed = {d["scenario_id"]: d for d in index["descriptors"]}
    if indexed.get(scenario["scenario_id"]) != scenario:
        raise ValueError("descriptor differs from S2 index")
    info = manifest["workloads"][relative.as_posix()]
    if info["payload_bytes"] != 1024 or info["payload_construction"] != "SHA256(UTF-8 key) repeated then truncated to 1024 bytes":
        raise ValueError("unsupported S2 payload specification")
    if info["sha256"] != scenario["workload_sha256"] or manifest["config_sha256"] != scenario["config_sha256"]:
        raise ValueError("S2 workload/config metadata mismatch")
    companion = manifest["scenario_metadata"][scenario["scenario_id"]]
    control = indexed[companion["matched_control_id"]]
    for key in ("trace_id", "layer", "phase_lengths", "capacity_fraction", "budget_bytes", "seed", "policies", "config_sha256"):
        if control[key] != scenario[key]:
            raise ValueError("incompatible matched control descriptor")
    if control["scan_fraction"] != 0:
        raise ValueError("matched control must have zero scan")
    source = manifest["datasets"][scenario["trace_id"]]
    return dict(status="linked_S2_manifest_and_index", source_url=source["source_url"],
                source_commit=source["source_commit_or_version"], raw_prefix_sha256=source["sha256_source_or_prefix"],
                base_slice_sha256=info["base_slice_sha256"], manifest_sha256=sha256_file(manifest_path),
                descriptor_index_sha256=sha256_file(index_path)), dict(scenario_id=control["scenario_id"],
                                                                    workload_sha256=control["workload_sha256"])


class _Memory:
    def __init__(self, budget, ghost):
        self.budget, self.ghost_limit = budget, ghost
        self.phase_peak = self.request_peak = 0
        self.mutations = []

    def observe(self, resident, ghost):
        if not (0 <= resident <= self.budget-self.ghost_limit and 0 <= ghost <= self.ghost_limit):
            raise ValueError("mutation exceeded partition")
        self.mutations.append([resident, ghost])
        self.phase_peak = max(self.phase_peak, resident+ghost)
        self.request_peak = max(self.request_peak, resident+ghost)


def _rss(process):
    try:
        return process.memory_info().rss
    except psutil.Error:
        return None


def _retention(hot_keys, snapshots):
    hot = set(hot_keys)
    pre = hot.intersection(snapshots["after_pre"]["resident_keys"])
    result = {"hot_keys": list(hot_keys), "hot_set_size": len(hot), "present_pre": sorted(pre), "boundaries": {}}
    for phase in ("pre", "scan", "post"):
        present = hot.intersection(snapshots["after_"+phase]["resident_keys"])
        retained = pre.intersection(present)
        result["boundaries"][phase] = dict(present_hot_keys=sorted(present), present_hot_count=len(present),
                                          present_fraction=len(present)/len(hot) if hot else None,
                                          present_denominator=len(hot), retained_from_pre=sorted(retained),
                                          retained_fraction=len(retained)/len(pre) if pre else None,
                                          retention_denominator=len(pre),
                                          unavailable_reasons={**({"present_fraction": "empty hot set"} if not hot else {}),
                                                               **({"retained_fraction": "no hot keys resident before scan"} if not pre else {})})
    return result


def _execute_replay(scenario, requests, policy_name, repeat, folder, *, fixture_only=False, matched_control=None):
    """One replay implementation for validated core inputs and explicit test adapters."""
    policy = create_policy(policy_name, scenario["budget_bytes"], scenario["ghost_fraction"])
    g = Fraction(str(scenario["ghost_fraction"]))
    reserve = (scenario["budget_bytes"]*g.numerator)//g.denominator if policy_name == "lru_twohit" else 0
    memory = _Memory(scenario["budget_bytes"], reserve)
    process = psutil.Process()
    snapshots = {"initial": policy.snapshot()}
    validate_record("snapshot", snapshots["initial"])
    state = policy._metrics()
    _check_scalars(state, scenario["budget_bytes"], reserve)
    summaries, phase_metrics, windows, pre_frequency = {}, {}, [], Counter()
    hot_keys, samples, index = [], [], 0
    started_ns = None
    folder.mkdir(parents=True, exist_ok=True)
    policy._set_memory_observer(memory.observe)
    try:
        with (folder/"requests.jsonl.gz").open("wb") as request_file, (folder/"events.jsonl.gz").open("wb") as event_file:
            with gzip.GzipFile(filename="", mode="wb", fileobj=request_file, compresslevel=1, mtime=0) as request_log, \
                    gzip.GzipFile(filename="", mode="wb", fileobj=event_file, compresslevel=1, mtime=0) as event_log:
                for phase in PHASES:
                    opening = dict(state)
                    memory.phase_peak = state["resident_bytes"]+state["ghost_bytes"]
                    requested_bytes = hit_bytes = 0
                    phase_samples = [sample for sample in [_rss(process)] if sample is not None]
                    window_hits = window_misses = 0
                    start_cpu, start_ns = time.process_time(), time.perf_counter_ns()
                    if started_ns is None:
                        started_ns = start_ns
                    for phase_offset in range(scenario["phase_lengths"][phase]):
                        row = requests[index]
                        if row.phase != phase or row.seq != index:
                            raise ValueError("replay received invalid phase/request sequence")
                        memory.mutations = []
                        memory.request_peak = state["resident_bytes"]+state["ghost_bytes"]
                        found = policy.lookup(row.key)
                        if found.hit:
                            value = found.value
                        else:
                            value = payload_for_key(row.key, row.size_bytes)
                            policy.complete_miss(row.key, value)
                        if not isinstance(value, bytes) or len(value) != row.size_bytes:
                            raise ValueError("cached/backend payload length/type mismatch")
                        if phase_offset+1 == scenario["phase_lengths"][phase]:
                            end_ns, end_cpu = time.perf_counter_ns(), time.process_time()
                        state = policy._metrics()
                        _check_scalars(state, scenario["budget_bytes"], reserve)
                        if state["requests"] != index+1 or state["completed_misses"] != state["misses"]:
                            raise ValueError("sequential exactly-once completion invariant failed")
                        requested_bytes += row.size_bytes
                        hit_bytes += row.size_bytes*found.hit
                        if phase == "pre":
                            pre_frequency[row.key] += 1
                        record = dict(seq=row.seq, phase=phase, key=row.key, size_bytes=row.size_bytes,
                                      is_scan=row.is_scan, hit=found.hit, **{k: None for k in NULL_REQUEST},
                                      unavailable_reasons={k: REQUEST_REASON for k in NULL_REQUEST})
                        if phase_offset == 0:
                            validate_record("request", record)
                        request_log.write(canonical_json(record))
                        event_log.write(canonical_json(dict(seq=row.seq, phase=phase, scalars=state,
                                                            memory_mutations=memory.mutations,
                                                            request_peak_logical_bytes=memory.request_peak,
                                                            payload_sha256=hashlib.sha256(value).hexdigest())))
                        if phase == "post":
                            window_hits += int(found.hit)
                            window_misses += int(not found.hit)
                            w = scenario["recovery_window"]
                            if (phase_offset+1) % w == 0 or phase_offset+1 == scenario["phase_lengths"]["post"]:
                                count = window_hits+window_misses
                                windows.append(dict(window_index=len(windows), start_offset=phase_offset+1-count,
                                                    end_offset_exclusive=phase_offset+1, request_count=count,
                                                    hits=window_hits, misses=window_misses,
                                                    hit_rate=window_hits/count, complete=count == w))
                                window_hits = window_misses = 0
                        index += 1
                        if (phase_offset+1) % 1000 == 0:
                            sample = _rss(process)
                            if sample is not None:
                                phase_samples.append(sample)
                    if end_ns < start_ns or end_cpu < start_cpu:
                        raise ValueError("invalid measured monotonic/CPU interval")
                    sample = _rss(process)
                    if sample is not None:
                        phase_samples.append(sample)
                    samples.extend(phase_samples)
                    delta = {k: state[k]-opening[k] for k in COUNTERS}
                    if any(v < 0 for v in delta.values()):
                        raise ValueError("negative phase counter delta")
                    summary = dict(request_count=delta["requests"], successes=delta["requests"], errors=0,
                                   hits=delta["hits"], misses=delta["misses"], requested_bytes=requested_bytes,
                                   hit_bytes=hit_bytes, modeled_backend_reads=delta["misses"],
                                   admissions=delta["admissions"], rejects=delta["admission_rejects"],
                                   resident_evictions=delta["evictions"], evicted_bytes=delta["evicted_bytes"],
                                   ghost_evictions=delta["ghost_evictions"], ghost_evicted_bytes=delta["ghost_evicted_bytes"],
                                   duplicate_completions=delta["duplicate_completions"],
                                   **{k: delta[k] for k in ("admission_rejects_first_touch", "admission_rejects_oversized_resident",
                                                          "admission_rejects_oversized_ghost")},
                                   peak_logical_bytes=memory.phase_peak, peak_rss_bytes=max(phase_samples) if phase_samples else None,
                                   cpu_s=end_cpu-start_cpu, wall_start_ns=start_ns, wall_end_ns=end_ns,
                                   duration_s=(end_ns-start_ns)/1e9, **{k: None for k in NULL_PHASE},
                                   unavailable_reasons={**{k: REQUEST_REASON for k in NULL_PHASE},
                                                        **({"peak_rss_bytes": "RSS sampling unavailable"} if not phase_samples else {})})
                    validate_record("phase_summary", summary)
                    if summary["request_count"] != scenario["phase_lengths"][phase]:
                        raise ValueError("phase request count mismatch")
                    summaries[phase] = summary
                    phase_metrics[phase] = {**_rates(delta["requests"], delta["hits"], requested_bytes, hit_bytes, delta["misses"]),
                                             "end_resident_bytes": state["resident_bytes"], "end_ghost_bytes": state["ghost_bytes"],
                                             "end_logical_bytes": state["resident_bytes"]+state["ghost_bytes"],
                                             "peak_logical_bytes": memory.phase_peak}
                    snapshots["after_"+phase] = policy.snapshot()
                    validate_record("snapshot", snapshots["after_"+phase])
                    if phase == "pre":
                        size = max(1, math.ceil(len(pre_frequency)*.01)) if pre_frequency else 0
                        hot_keys = sorted(pre_frequency, key=lambda k: (-pre_frequency[k], k))[:size]
                        pre_frequency.clear()
        ended_ns = end_ns
    finally:
        policy._set_memory_observer(None)
    totals = {}
    for label, phases in (("all", PHASES), ("measured", ("pre", "scan", "post"))):
        totals[label] = {key: sum(summaries[p][key] for p in phases) for key in (
            "request_count", "successes", "errors", "hits", "misses", "requested_bytes", "hit_bytes",
            "modeled_backend_reads", "admissions", "rejects", "resident_evictions", "evicted_bytes",
            "ghost_evictions", "ghost_evicted_bytes", "duplicate_completions", "admission_rejects_first_touch",
            "admission_rejects_oversized_resident", "admission_rejects_oversized_ghost")}
        x = totals[label]
        x.update(_rates(x["request_count"], x["hits"], x["requested_bytes"], x["hit_bytes"], x["misses"]))
    scientific = dict(totals=totals, phase_metrics=phase_metrics, final_scalars=state,
                      overall_peak_logical_bytes=state["peak_logical_bytes"], hot_set=_retention(hot_keys, snapshots))
    window_data = dict(schema_version=2, observation_only=True,
                       evidence_class="FIXTURE_ONLY" if fixture_only else "DEVELOPMENT_ONLY",
                       scenario_id=scenario["scenario_id"], policy=policy_name, repeat=repeat,
                       post_requests=scenario["phase_lengths"]["post"], window_size=scenario["recovery_window"],
                       matched_control={**matched_control, "repeat": repeat} if matched_control else None,
                       unavailable_reasons={"recovery": "Pending matched-control replay/window comparison at S6."}, windows=windows)
    write_json(folder/"snapshots.json", snapshots)
    write_json(folder/"windows.json", window_data)
    write_json(folder/"metrics.json", dict(schema_version=2, fixture_only=fixture_only,
                                         evidence_class=window_data["evidence_class"], scientific=scientific))
    files = ("requests.jsonl.gz", "events.jsonl.gz", "snapshots.json", "windows.json", "metrics.json")
    write_json(folder/"integrity.json", {name: sha256_file(folder/name) for name in files})
    return dict(phase_summaries=summaries, wall_s=(ended_ns-started_ns)/1e9,
                measured_wall_s=sum(summaries[p]["duration_s"] for p in ("pre", "scan", "post")),
                peak_sampled_rss_bytes=max(samples) if samples else None, scientific=scientific)


def _metadata(provenance, run_id):
    repo = Path(__file__).resolve().parents[2]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("actual source commit unavailable; frozen run schema requires a SHA")
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=repo, text=True))
    return commit, dict(evidence_class="DEVELOPMENT_ONLY", run_id=run_id, input_provenance=provenance,
                        code_worktree_dirty=dirty, source_sha256={name: sha256_file(Path(__file__).with_name(name))
                        for name in ("policies.py", "simulator.py", "payloads.py", "contracts.py")},
                        software_versions=dict(python=platform.python_version(), psutil=version("psutil")),
                        hardware=dict(platform=platform.platform(), logical_cpus=os.cpu_count(),
                                      total_ram_bytes=psutil.virtual_memory().total),
                        rss_sampling="whole simulation process, phase opening/closing and every 1000 requests; sampled peak, not allocator/logical bytes",
                        cpu_source="process_time seconds from phase dispatch through final payload completion, including earlier logging/checks")


def run(scenario: dict, workload_path: Path, policy_name: str, repeat: int, output_dir: Path) -> dict:
    _validate_scenario(scenario, policy_name, repeat)
    root = Path(output_dir).resolve()
    if root.exists() and not root.is_dir():
        raise NotADirectoryError("output root must be a directory")
    relative = f"raw/sim/{scenario['scenario_id']}/{policy_name}"
    parent = rooted(root, relative)
    summary_path, bundle = parent/f"run_{repeat}.json", parent/f"run_{repeat}"
    if summary_path.exists() or bundle.exists() or (parent/f"run_{repeat}.failed.json").exists():
        raise FileExistsError("run ID already exists; select a new experiment/attempt root")
    requests = _read_requests(Path(workload_path), scenario)
    provenance, matched_control = _input_provenance(scenario, workload_path)
    run_id = f"{scenario['scenario_id']}/{policy_name}/run_{repeat}"
    commit, system = _metadata(provenance, run_id)
    ctx = execution_context(root, run_id)
    system.update(ctx)
    system["evidence_class"] = "OFFICIAL" if ctx["purpose"] == "official" else "DEVELOPMENT_ONLY"
    preserve_failure = (root/"manifests/experiment.json").exists()
    parent.mkdir(parents=True, exist_ok=True)
    lock = parent/f".run_{repeat}.lock"
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    temporary = None
    promoted = False
    completed = False
    try:
        if summary_path.exists() or bundle.exists():
            raise FileExistsError("run ID reserved by another writer")
        temporary = Path(tempfile.mkdtemp(prefix=f".run_{repeat}.", suffix=".tmp", dir=parent))
        started = datetime.now(timezone.utc).isoformat()
        result = _execute_replay(scenario, requests, policy_name, repeat, temporary, matched_control=matched_control)
        if preserve_failure:
            seal(temporary)
            verify(temporary)
            system["storage_manifest"] = f"{relative}/run_{repeat}/storage.json"
        system["ended_utc"] = utc()
        bundle_relative = f"{relative}/run_{repeat}"
        system.update(peak_sampled_rss_bytes=result["peak_sampled_rss_bytes"], sidecars={
            name: f"{bundle_relative}/{name}.json" for name in ("snapshots", "windows", "metrics", "integrity")},
            events=f"{bundle_relative}/events.jsonl.gz")
        manifest = dict(schema_version=2, contract_version=2, fixture_only=False, scenario_id=scenario["scenario_id"],
                        layer="sim", policy=policy_name, repeat=repeat, status="ok", seed=scenario["seed"],
                        workload_sha256=scenario["workload_sha256"], config_sha256=scenario["config_sha256"],
                        commit=commit, started_utc=started, wall_s=result["wall_s"], measured_wall_s=result["measured_wall_s"],
                        budget_bytes=scenario["budget_bytes"], actual_scan_fraction=scenario["actual_scan_fraction"],
                        concurrency=1, offered_rps=None, scenario=scenario, phase_summaries=result["phase_summaries"],
                        recovery=None, request_log=f"{bundle_relative}/requests.jsonl.gz",
                        window_log=f"{bundle_relative}/windows.json", system_measurements=system, error_messages=[],
                        unavailable_reasons={"recovery": "Pending matched-control replay/window comparison at S6."})
        validate_record("run", manifest)
        os.rename(temporary, bundle)
        promoted = True
        write_json(summary_path, manifest)  # authoritative completion marker, published last
        completed = True
        return manifest
    except BaseException as error:
        partial = bundle if promoted else temporary
        if preserve_failure and partial is not None and partial.exists():
            write_json(parent/f"run_{repeat}.failed.json", dict(attempt_schema_version=1,
                       status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed",
                       error_type=type(error).__name__, partial_path=partial.relative_to(root).as_posix(), completed_marker=False))
        raise
    finally:
        os.close(descriptor)
        lock.unlink()
        victim = bundle if promoted and not completed else temporary
        if not preserve_failure and victim is not None and victim.exists():
            resolved = victim.resolve()
            if not resolved.is_relative_to(parent.resolve()) or resolved.parent != parent.resolve():
                raise RuntimeError("refusing cleanup outside owned output parent")
            if victim == bundle and completed:
                raise RuntimeError("refusing cleanup of completed output")
            shutil.rmtree(resolved)
