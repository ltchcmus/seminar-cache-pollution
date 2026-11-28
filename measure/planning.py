"""Deterministic full-matrix expansion and paired scheduling; no replay imports."""
from collections import Counter
import hashlib
import random

from cachepol.contracts import validate_config, validate_descriptor
from cachepol.storage import canonical_json
from cachepol.simulator import _validate_scenario


def expand(config, descriptors, profile="core"):
    if profile not in ("core", "sim-only", "development", "pilot", "pilot-paired"):
        raise ValueError("invalid execution profile")
    validate_config(config)
    cfg_hash = hashlib.sha256(canonical_json(config)).hexdigest()
    found = {}
    for d in descriptors:
        validate_descriptor(d)
        _validate_scenario(d, d["policies"][0], 1, layer=d["layer"])
        if d["profile"] != "core":
            raise ValueError("frozen matrix requires core descriptors")
        key = (d["layer"], d["trace_id"], d["capacity_fraction"], d["scan_fraction"])
        if key in found or d["config_sha256"] != cfg_hash or d["policies"] != config[d["layer"]]["policies"] or d["repeats"] != 5:
            raise ValueError("duplicate/incompatible prepared descriptor")
        found[key] = d
    expected = {(layer, trace, capacity, fraction) for layer in ("sim", "db")
                for trace in config[layer]["trace_ids"]
                for capacity in config[layer].get("capacity_fractions", config["capacity_fractions"])
                for fraction in config[layer].get("scan_fractions", config["scan_fractions"])}
    if set(found) != expected:
        raise ValueError("prepared index omits/adds a frozen condition")
    for layer in ("sim", "db"):
        for trace in config[layer]["trace_ids"]:
            for fraction in config[layer].get("scan_fractions", config["scan_fractions"]):
                hashes = {d["workload_sha256"] for k, d in found.items() if k[0] == layer and k[1] == trace and k[3] == fraction}
                if len(hashes) != 1:
                    raise ValueError("workload differs across capacity comparisons")
    rng, runs = random.Random(config["seed"]), []
    for layer in ("sim", "db"):
        if profile == "sim-only" and layer == "db": continue
        repeats = range(1, 6) if profile in ("core", "sim-only") else (1,)
        for repeat in repeats:
            conditions = sorted((k for k in found if k[0] == layer))
            rng.shuffle(conditions)
            for key in conditions:
                d = found[key]
                if profile == "pilot-paired" and (d["trace_id"] != "cluster052" or d["capacity_fraction"] != .05 or d["scan_fraction"] not in (0, .25)):
                    continue
                if profile == "development" and (d["trace_id"] != "cluster052" or d["capacity_fraction"] != .05 or d["scan_fraction"] != .25):
                    continue
                if profile == "pilot" and layer == "sim" and (d["trace_id"] != "cluster052" or d["capacity_fraction"] != .05 or d["scan_fraction"] != .25):
                    continue
                pair = ["lru_all", "lru_twohit"]
                rng.shuffle(pair)
                policies = pair + (["lfu_all"] if layer == "sim" else [])
                if profile == "development": policies = ["lru_all"]
                if profile == "pilot-paired": policies = pair
                for policy in policies:
                    run_id = f"{d['scenario_id']}/{policy}/run_{repeat}"
                    runs.append(dict(order=len(runs), run_id=run_id, scenario_id=d["scenario_id"], layer=layer,
                                     policy=policy, repeat=repeat, paired_block=f"{d['scenario_id']}/repeat_{repeat}",
                                     workload_sha256=d["workload_sha256"], budget_bytes=d["budget_bytes"],
                                     request_count=sum(d["phase_lengths"].values())))
    counts = Counter(r["layer"] for r in runs)
    if profile == "core" and counts != {"sim": 360, "db": 20}:
        raise ValueError("core matrix count mismatch")
    if len({r["run_id"] for r in runs}) != len(runs):
        raise ValueError("duplicate planned run ID")
    return dict(plan_version=1, scientific_schema_version=2, profile=profile, seed=config["seed"],
                config_sha256=cfg_hash, scheduling="SIM then DB; repeat blocks, seeded condition shuffle, adjacent randomized LRU/two-hit pair, LFU after pair",
                counts=dict(counts), total_runs=len(runs), total_requests=sum(r["request_count"] for r in runs), runs=runs)
