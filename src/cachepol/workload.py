"""Deterministic data preparation, never policy replay or benchmark evaluation."""
from collections import Counter
import csv
from fractions import Fraction
import hashlib
from importlib.metadata import version
import io
import json
import math
from pathlib import Path
import platform
import random
import subprocess

from cachepol.contracts import validate_config, validate_descriptor
from cachepol.storage import canonical_json, rooted, write_atomic, write_json
from cachepol.trace import (SOURCES, SOURCE_COMMIT, SOURCE_DOCUMENTS, DataError, acquire_prefix,
                            base_profile, normalized_rows, parse_prefix,
                            verify_source_documents, write_normalized)

PHASES = ("warmup", "pre", "scan", "post")
FIELDS = ("seq", "phase", "key", "size_bytes", "is_scan", "source_seq")


def _fraction(value, *, zero=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("fraction must be finite numeric data")
    result = Fraction(str(value))
    if not (0 <= result <= 1 if zero else 0 < result < 1):
        raise ValueError("fraction outside permitted range")
    return result


def budget_fields(base_rows: list[dict], capacity_fraction: float, ghost_fraction: float = .10) -> dict:
    capacity, ghost = _fraction(capacity_fraction), _fraction(ghost_fraction)
    keys = {row["key"] for row in base_rows}
    if not keys:
        raise ValueError("empty base working set")
    costs = [1024+len(key.encode("utf-8"))+64 for key in keys]
    working, maximum = sum(costs), max(costs)
    nominal = (working*capacity.numerator)//capacity.denominator
    minimum = ((16*maximum-1)*ghost.denominator)//(ghost.denominator-ghost.numerator)+1
    effective = max(nominal, minimum)
    reserve = (effective*ghost.numerator)//ghost.denominator
    return dict(capacity_fraction=capacity_fraction, base_working_set_bytes=working,
                max_base_entry_cost_bytes=maximum, nominal_budget_bytes=nominal,
                minimum_budget_bytes=minimum, budget_bytes=effective,
                minimum_budget_adjusted=effective != nominal, ghost_fraction=ghost_fraction,
                ghost_reserve_bytes=reserve, resident_budget_twohit_bytes=effective-reserve)


def scan_permutation(scan_length: int, seed: int) -> list[int]:
    if type(scan_length) is not int or scan_length <= 0 or type(seed) is not int:
        raise ValueError("scan length and seed must be valid integers")
    permutation = list(range(scan_length))
    random.Random(seed).shuffle(permutation)
    return permutation


def selected_positions(permutation: list[int], fraction: float) -> list[int]:
    _fraction(fraction, zero=True)
    if sorted(permutation) != list(range(len(permutation))):
        raise ValueError("invalid permutation")
    return sorted(permutation[:round(fraction*len(permutation))])


def fingerprint(positions: list[int]) -> str:
    return hashlib.sha256(json.dumps(positions, separators=(",", ":")).encode("ascii")).hexdigest()


def phase_boundaries(lengths: dict) -> dict:
    if set(lengths) != set(PHASES) or any(type(lengths[p]) is not int or lengths[p] <= 0 for p in PHASES):
        raise ValueError("invalid phase lengths")
    end, result = 0, {}
    for phase in PHASES:
        result[phase] = dict(start_seq=end, end_seq_exclusive=end+lengths[phase])
        end += lengths[phase]
    return result


def generate_rows(base_rows: list[dict], trace_id: str, layer: str, lengths: dict,
                  positions: list[int], seed: int):
    boundaries = phase_boundaries(lengths)
    if layer not in ("sim", "db") or type(seed) is not int:
        raise ValueError("invalid layer or seed")
    if len(base_rows) != sum(lengths.values()):
        raise ValueError("base length differs from phase lengths")
    if any(row["seq"] != i or not row["key"].startswith(f"real:{trace_id}:")
           for i, row in enumerate(base_rows)):
        raise ValueError("noncanonical base sequence or key namespace")
    if (any(type(i) is not int or not 0 <= i < lengths["scan"] for i in positions)
            or len(set(positions)) != len(positions)):
        raise ValueError("invalid replacement positions")
    selected = set(positions)
    for phase in PHASES:
        for seq in range(boundaries[phase]["start_seq"], boundaries[phase]["end_seq_exclusive"]):
            offset = seq-boundaries["scan"]["start_seq"]
            injected = phase == "scan" and offset in selected
            key = f"scan:{trace_id}-{layer}:{seed}:{offset}" if injected else base_rows[seq]["key"]
            yield dict(seq=seq, phase=phase, key=key, size_bytes=1024,
                       is_scan=int(injected), source_seq="" if injected else seq)


def payload_for_key(key: str, size_bytes: int = 1024) -> bytes:
    if not isinstance(key, str) or type(size_bytes) is not int or size_bytes <= 0:
        raise ValueError("payload needs a string key and positive integer size")
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return (digest*((size_bytes+len(digest)-1)//len(digest)))[:size_bytes]


def _write_workload(target, rows):
    def write(stream):
        wrapper = io.TextIOWrapper(stream, encoding="utf-8", newline="", write_through=True)
        try:
            writer = csv.DictWriter(wrapper, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            wrapper.flush()
        finally:
            wrapper.detach()
    return write_atomic(target, write)


def _scenario_id(trace, layer, capacity, fraction):
    return f"{trace}-{layer}-c{round(capacity*100):02d}-s{round(fraction*100):02d}"


def prepare(config: dict, data_dir: Path, *, offline: bool = False) -> list[dict]:
    validate_config(config)
    if platform.python_version() != "3.12.5" or platform.python_implementation() != "CPython":
        raise RuntimeError("frozen core RNG requires CPython 3.12.5")
    root = Path(data_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    documents = verify_source_documents(root, offline=offline)
    config_sha = hashlib.sha256(canonical_json(config)).hexdigest()
    parsed, datasets = {}, {}
    for trace in config["sim"]["trace_ids"]:
        source = SOURCES[trace]
        path = acquire_prefix(source, root, offline=offline)
        parsed[trace] = parse_prefix(path, source)
        datasets[trace] = dict(source_url=source.url, source_file=f"samples/2020Mar/{trace}",
                               source_commit_or_version=SOURCE_COMMIT, raw_prefix_bytes=source.prefix_bytes,
                               sha256_source_or_prefix=source.sha256, raw_path=f"raw/{trace}.prefix",
                               hashed_byte_offsets=[0, source.prefix_bytes-1], license="CC-BY-4.0",
                               format="headerless UTF-8 seven-column CSV", statistics=parsed[trace].statistics,
                               canonical_sizing="first positive GET/GETS size in full verified prefix, else 1024")
    descriptors, bases, workloads, companions = [], {}, {}, {}
    for layer in ("sim", "db"):
        spec = config[layer]
        for trace in spec["trace_ids"]:
            count = sum(spec["phase_lengths"].values())
            base_id = f"{trace}-{count}"
            base_path = f"normalized/{base_id}.csv"
            base_sha = write_normalized(parsed[trace], count, rooted(root, base_path))
            base = list(normalized_rows(parsed[trace], count))
            bases[base_id] = dict(path=base_path, sha256=base_sha, profile=base_profile(parsed[trace], count))
            permutation = scan_permutation(spec["phase_lengths"]["scan"], config["seed"])
            fractions = spec.get("scan_fractions", config["scan_fractions"])
            for fraction in fractions:
                positions = selected_positions(permutation, fraction)
                path = f"workloads/{trace}-{layer}-s{round(fraction*100):02d}.csv"
                digest = _write_workload(rooted(root, path), generate_rows(
                    base, trace, layer, spec["phase_lengths"], positions, config["seed"]))
                key_sizes = Counter(len(f"scan:{trace}-{layer}:{config['seed']}:{i}".encode("utf-8")) for i in positions)
                workloads[path] = dict(path=path, sha256=digest, trace_id=trace, layer=layer,
                                       base_id=base_id, base_slice_sha256=base_sha,
                                       raw_prefix_sha256=SOURCES[trace].sha256,
                                       phase_lengths=spec["phase_lengths"], phase_boundaries=phase_boundaries(spec["phase_lengths"]),
                                       scan_fraction=fraction, replacement_count=len(positions),
                                       actual_scan_fraction=len(positions)/spec["phase_lengths"]["scan"],
                                       seed=config["seed"], generated_key_namespace=f"scan:{trace}-{layer}:{config['seed']}:<scan-offset>",
                                       generated_key_utf8_bytes_histogram=dict(sorted(key_sizes.items())),
                                       payload_bytes=1024, payload_construction="SHA256(UTF-8 key) repeated then truncated to 1024 bytes",
                                       replacement_permutation_sha256=fingerprint(permutation),
                                       replacement_positions_sha256=fingerprint(positions))
            for capacity in spec.get("capacity_fractions", config["capacity_fractions"]):
                budget = budget_fields(base, capacity, config["ghost_fraction"])
                for fraction in fractions:
                    path = f"workloads/{trace}-{layer}-s{round(fraction*100):02d}.csv"
                    info = workloads[path]
                    descriptor = dict(schema_version=2, contract_version=2, profile="core", ablation_id=None,
                                      scenario_id=_scenario_id(trace, layer, capacity, fraction), layer=layer, trace_id=trace,
                                      scan_fraction=fraction, actual_scan_fraction=info["actual_scan_fraction"], **budget,
                                      workload_path=path, workload_sha256=info["sha256"], config_sha256=config_sha,
                                      phase_lengths=spec["phase_lengths"], seed=config["seed"], policies=list(spec["policies"]),
                                      repeats=config["repeats"], concurrency=spec["concurrency"], offered_rps=spec["offered_rps"],
                                      workload_group_id=f"{trace}-{layer}", python_version=config["python_version"],
                                      rng_implementation=config["rng"]["implementation"], rng_seed_derivation=config["rng"]["seed_derivation"],
                                      replacement_permutation_sha256=info["replacement_permutation_sha256"],
                                      replacement_positions_sha256=info["replacement_positions_sha256"],
                                      **{key: spec[key] for key in ("recovery_window", "recovery_consecutive_windows",
                                                                  "recovery_threshold", "recovery_censor_limit")})
                    validate_descriptor(descriptor)
                    descriptors.append(descriptor)
                    companions[descriptor["scenario_id"]] = dict(
                        base_id=base_id, workload_metadata_path=path,
                        matched_control_id=_scenario_id(trace, layer, capacity, 0),
                        matched_control_workload_path=f"workloads/{trace}-{layer}-s00.csv")
    write_json(rooted(root, "scenarios.json"), dict(schema_version=2, contract_version=2,
                                                  config_sha256=config_sha, descriptors=descriptors))
    write_json(rooted(root, "manifest.json"), dict(schema_version=2, contract_version=2,
                                                 kind="dataset-and-workload-preparation", config_sha256=config_sha,
                                                 acquisition_manifest="acquisition.json", source_documents=documents,
                                                 datasets=datasets, bases=bases, workloads=workloads,
                                                 scenario_metadata=companions, descriptor_index="scenarios.json"))
    acquisition = rooted(root, "acquisition.json")
    receipts = {s.trace_id: json.loads(rooted(root, f"raw/{s.trace_id}.acquisition.json").read_text(encoding="utf-8"))
                for s in (*SOURCES.values(), *SOURCE_DOCUMENTS)}
    if acquisition.exists():
        existing = json.loads(acquisition.read_text(encoding="utf-8"))
        archived = existing.get("source_receipts", {})
        if existing.get("schema_version") != 2 or set(archived) != set(receipts):
            raise DataError("acquisition manifest conflicts with verified source receipts")
        # A published manifest records first adoption. A fresh clone downloads
        # the same pinned bytes at a different time, with a different method or
        # ETag; compare stable provenance, never overwrite historical metadata.
        for source in (*SOURCES.values(), *SOURCE_DOCUMENTS):
            identity = dict(trace_id=source.trace_id, source_url=source.url, source_commit=SOURCE_COMMIT,
                            raw_bytes=source.prefix_bytes, raw_sha256=source.sha256)
            for recorded in (archived[source.trace_id], receipts[source.trace_id]):
                if any(recorded.get(key) != value for key, value in identity.items()):
                    raise DataError("acquisition manifest source identity mismatch")
    else:
        try:
            repo = Path(__file__).resolve().parents[2]
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=repo, text=True))
        except (OSError, subprocess.CalledProcessError):
            commit, dirty = None, None
        write_json(acquisition, dict(schema_version=2, source_receipts=receipts, code_commit=commit, code_worktree_dirty=dirty,
            generator_source_sha256={name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                                     for name in ("trace.py", "workload.py", "contracts.py", "storage.py")},
            software_versions={"python": platform.python_version(), "httpx": version("httpx"), "jsonschema": version("jsonschema")}))
    return descriptors
