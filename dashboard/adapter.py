"""Dashboard adapters. Framework-free and separate from the research runner."""
import csv
import gzip
import hashlib
from itertools import islice
import json
import os
from pathlib import Path

from cachepol.policies import create_policy

ROOT = Path(__file__).resolve().parents[1]
POLICIES = ("lru_all", "lru_twohit", "lfu_all")
STAGING = ROOT / "data/s7-development"
PRESETS = {
    "hot": "a a b a b a a b",
    "scan": "a a b b s1 s2 s3 s4 s5 a b a b",
    "cardinality": " ".join(f"key{i:02}" for i in range(30)),
}


def read_json(path):
    return json.loads(path.read_bytes())


def limit_int(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Enter an integer from {low} to {high}.")
    return value


def keys(sequence, maximum=120):
    if not isinstance(sequence, str):
        raise ValueError("Enter keys separated by spaces.")
    values = sequence.split()
    if not 1 <= len(values) <= maximum or any(len(k.encode("utf8")) > 128 or "\0" in k for k in values):
        raise ValueError(f"Supply 1–{maximum} keys of at most 128 UTF-8 bytes each.")
    return values


def fixture(preset):
    if preset in ("original", "counterexample"):
        file = "workload.csv" if preset == "original" else "counterexample.csv"
        with (ROOT / "tests/fixtures" / file).open(newline="", encoding="utf8") as stream:
            rows = list(csv.DictReader(stream))
        return dict(sequence=" ".join(row["key"] for row in rows),
                    size=1024, budget=2500 if preset == "original" else 2200)
    if preset in PRESETS:
        return dict(sequence=PRESETS[preset], size=1024, budget=2500)
    raise ValueError("Unknown preset.")


def playground(body):
    sequence = keys(body.get("sequence"))
    budget = limit_int(body.get("budget"), 1, 1048576)
    size = limit_int(body.get("size"), 1, 16384)
    selected = body.get("policies")
    if not isinstance(selected, list) or not selected or len(selected) > 3:
        raise ValueError("Choose one or more policies.")
    if any(p not in POLICIES for p in selected) or len(set(selected)) != len(selected):
        raise ValueError("Unknown or duplicate policy.")
    policies = {name: create_policy(name, budget) for name in selected}
    payload = bytes(size)
    steps = []
    for index, key in enumerate(sequence, 1):
        snapshots = {}
        for name, policy in policies.items():
            hit = policy.lookup(key).hit
            if not hit:
                policy.complete_miss(key, payload)
            state = policy.snapshot()
            # Snapshot exposes sorted keys. The frozen policy's ordering and LFU buckets
            # are observed read-only here, never used to drive its decisions.
            state["resident_order"] = list(policy._resident) if name != "lfu_all" else None
            if name == "lfu_all":
                state["frequency_groups"] = []
                bucket = policy._first_bucket
                while bucket is not None:
                    state["frequency_groups"].append(dict(frequency=bucket.frequency, keys=list(bucket.keys)))
                    bucket = bucket.next
            snapshots[name] = dict(hit=hit, **state)
        steps.append(dict(index=index, key=key, policies=snapshots))
    return dict(steps=steps, budget=budget, size=size)


def within(root, relative):
    if not isinstance(relative, str) or not relative or len(relative) > 1000:
        raise ValueError("Choose a valid relative path.")
    if "\\" in relative or ":" in relative:
        raise ValueError("Use forward slashes and a relative path.")
    candidate = Path(relative)
    if candidate.is_absolute() or any(p == ".." or p.startswith(".") for p in candidate.parts):
        raise ValueError("Path is outside the approved directory.")
    root = root.resolve()
    path = (root / candidate).resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError("Path is outside the approved directory.")
    # Deny aliases so reported lineage and downloaded evidence refer to the same path.
    if path != root / candidate:
        raise ValueError("Linked paths are unavailable.")
    return path


def artifact(root, relative):
    allowed_roots = {"raw", "manifests", "evaluation", "figures", "verification.json",
                     "claims.csv", "summary.csv", "phase_windows.csv", "smoke.json", "smoke.failed.json"}
    if any((root / marker).is_file() for marker in ("smoke.json", "smoke.failed.json")):
        allowed_roots.update({"original", "aabbaabb", "counterexample-adapted.csv"})
    path = within(root, relative)
    parts = Path(relative).parts
    if parts[0] not in allowed_roots or not path.is_file():
        raise ValueError("Artifact is outside the evidence inventory.")
    if not (path.suffix in {".json", ".csv", ".svg", ".png", ".txt", ".md", ".jsonl"}
            or path.name.endswith(".jsonl.gz")):
        raise ValueError("Unsupported artifact format.")
    return path


def sample(path, offset, count):
    if path.suffix == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as stream:
            return list(islice(csv.DictReader(stream), offset, offset + count))
    if path.name.endswith(".jsonl.gz") or path.suffix == ".jsonl":
        opener = gzip.open if path.name.endswith(".gz") else open
        with opener(path, "rt", encoding="utf8") as stream:
            return [json.loads(line) for line in islice(stream, offset, offset + count)]
    if path.suffix in {".json", ".txt", ".md"}:
        with path.open(encoding="utf-8-sig") as stream:
            return stream.read(65536)
    raise ValueError("Use open or download for image artifacts.")


def bundles(runtime):
    allowed = [ROOT / "results", STAGING / "official-staging", runtime / "runs"]
    predefined = [STAGING / "f15/final-pilot", STAGING / "f13/pilot with spaces"]
    found = list(predefined)
    for base in allowed:
        if not base.is_dir():
            continue
        for directory, dirs, files in os.walk(base):
            path = Path(directory)
            depth = len(path.relative_to(base).parts)
            dirs[:] = [d for d in dirs if not d.startswith(".") and
                       not ((path / d).is_symlink() or (path / d).is_junction())]
            if "manifests" in dirs or {"smoke.json", "smoke.failed.json"}.intersection(files):
                found.append(path)
                dirs[:] = []
            elif depth >= 4:
                dirs[:] = []
    result = {}
    for p in found:
        try:
            rel = p.relative_to(ROOT).as_posix()
            if within(ROOT, rel) != p:
                continue
            exp = p / "manifests/experiment.json"
            if not exp.is_file():
                exp = p / "manifests/collection.json"
            if exp.is_file():
                data = read_json(artifact(p, exp.relative_to(p).as_posix()))
                plan = data.get("plan", {})
                row = dict(purpose=data.get("purpose", "historical"), source=data.get("environment", {}).get("commit"),
                           machine=data.get("machine_session_id"), created=data.get("started_utc"),
                           planned=plan.get("total_runs"), profile=plan.get("profile"),
                           repeats=sorted({r["repeat"] for r in plan.get("runs", [])}))
            elif (p / "smoke.json").is_file():
                row = dict(purpose="fixture smoke", profile="fixture")
            elif (p / "smoke.failed.json").is_file():
                row = dict(purpose="incomplete fixture smoke", profile="fixture")
            else:
                continue
            identifier = hashlib.sha256(rel.encode()).hexdigest()[:16]
            result[identifier] = dict(row, id=identifier, path=rel, name=p.name)
        except (ValueError, OSError, TypeError, KeyError):
            continue
    return result


def inventory(root):
    rows = []
    folders = ("manifests", "evaluation", "figures", "raw")
    if any((root / marker).is_file() for marker in ("smoke.json", "smoke.failed.json")):
        folders += ("original", "aabbaabb")
    for folder in folders:
        parent = root / folder
        if parent.is_dir() and not (parent.is_symlink() or parent.is_junction()):
            for directory, dirs, files in os.walk(parent):
                base = Path(directory)
                dirs[:] = [d for d in dirs if not d.startswith(".") and
                           not ((base / d).is_symlink() or (base / d).is_junction())]
                for file in files:
                    rel = (base / file).relative_to(root).as_posix()
                    try:
                        path = artifact(root, rel)
                    except ValueError:
                        continue
                    rows.append(dict(path=rel, bytes=path.stat().st_size))
                if len(rows) >= 16000:
                    raise ValueError("Inventory exceeds the dashboard's 16,000-file display limit.")
    for file in ("verification.json", "claims.csv", "summary.csv", "phase_windows.csv", "smoke.json", "smoke.failed.json",
                 "counterexample-adapted.csv"):
        if (root / file).is_file():
            rows.append(dict(path=file, bytes=artifact(root, file).stat().st_size))
    return sorted(rows, key=lambda r: r["path"])
