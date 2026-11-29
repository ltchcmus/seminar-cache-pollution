"""Recheck F1.5 evidence and run the F2 matrix preflight without replay."""
import csv
import hashlib
import importlib.metadata as md
import itertools
import json
from pathlib import Path
import platform
import subprocess
import sys
from collections import Counter
import xml.etree.ElementTree as ET

from cachepol.execution import environment
from cachepol.storage import canonical_json

ROOT = Path("docs/qa/evidence")
OLD = ROOT / "f1_5"
OUT = ROOT / "f2"
CANDIDATE = "b29bb84f0f151f2cb4515ba0d9c67b91834d60cc"
TESTED = "d7fdd5d6144cf68fcce0a93cdab5ce0f327908d6"
MAIN = "1702241aaeb4f839ea8be7bf2d3b1bee9686c18d"
RC1 = "132ccb00fdb5b8e23de74c6311f6d23aada715b0"
REVIEWERS = {"hau": "751a9bf5", "thinh": "a79231bc"}


def git(*args):
    return subprocess.check_output(["git", *args])


def read(p):
    return json.loads(Path(p).read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(p):
    return digest(Path(p).read_bytes())


def save(name, value):
    (OUT / name).write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode())


def inventory(root, expected):
    assert {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} == set(expected)
    for rel, entry in expected.items():
        f = root / rel
        assert f.stat().st_size == entry["bytes"] and sha(f) == entry["sha256"], rel


def main():
    OUT.mkdir(exist_ok=True)
    assert git("rev-parse", "HEAD").decode().strip() == CANDIDATE
    assert git("rev-parse", "origin/main").decode().strip() == MAIN
    assert git("rev-parse", "origin/fix/rc1-qa-findings").decode().strip() == CANDIDATE
    assert git("rev-parse", "seminar-rc1^{commit}").decode().strip() == RC1
    for ref in (MAIN, TESTED, *REVIEWERS.values()):
        subprocess.run(["git", "merge-base", "--is-ancestor", ref, "HEAD"], check=True)
    for who, ref in REVIEWERS.items():
        assert not git("diff", "--name-only", ref, "HEAD", "--", f"reviews/{who}")
    frozen = ["src", "measure", "scripts", "tests", "data", "pyproject.toml", "requirements.in",
              "requirements.lock", "docker-compose.yml", ".gitignore", "results", "reviews",
              "docs/schemas", "docs/CONTRACT.md", "docs/CONTRACT_DECISIONS.md", "docs/EXPERIMENT_PROTOCOL.md"]
    assert not git("diff", "--name-only", TESTED, CANDIDATE, "--", *frozen)
    changed = dict()
    for file in git("diff", "--name-only", TESTED, CANDIDATE).decode().splitlines():
        assert file.startswith("docs/") or file in ("README.md", "AI-LOG.md")
        changed[file] = ("QA evidence helper" if file.endswith(".py") else "QA evidence"
                         if "/evidence/" in file else "documentation or ledger")
    f15 = read(OLD / "manifest.json")
    for rel, entry in f15.items():
        assert sha(OLD / rel) == entry["sha256"], rel
    pilot = Path("data/s7-development/f15/final-pilot")
    pilot_files = read(OLD / "pilot-files.json")
    inventory(pilot, pilot_files)
    run = read(pilot / "manifests/experiment.json")
    assert run["environment"]["commit"] == TESTED and not run["environment"]["code_worktree_dirty"]
    assert run["plan"]["total_runs"] == 8 and run["plan"]["total_requests"] == 288000
    assert read(OLD / "pilot-summary.json")["claim_count"] == 1024
    assert read(pilot / "manifests/evaluation.json")["figures"] == 40
    for stem, count in (("full", 874), ("oracle", 15)):
        suite = ET.parse(OLD / f"{stem}-junit.xml").getroot()[0]
        assert suite.get("tests") == str(count)
        assert all(suite.get(k) == "0" for k in ("errors", "failures", "skipped"))
    coverage = {}
    for label in ("technical", "scientific"):
        with (ROOT.parent / f"{label.upper()}_QA_LEDGER.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        coverage[label] = dict(Counter(r["f1_5_disposition"] for r in rows if r["subcase_id"].endswith("-00")))
    assert [a["PASS_REVALIDATED"] for a in coverage.values()] == [43, 37]
    rc1 = read(OLD / "historical-rc1-sha256.json")
    inventory(Path("results/pilot/s7-rc1"), rc1)
    assert not git("diff", "--name-only", RC1, CANDIDATE, "--", "results/pilot/s7-rc1")
    env = environment()
    assert env["source_sha256"] == run["environment"]["source_sha256"]
    fingerprint = digest(canonical_json(env["source_sha256"]))
    assert fingerprint == read(OLD / "identity.json")["source_fingerprint"]
    assert platform.python_version() == "3.12.5"
    pins = dict(x.split("==") for x in Path("requirements.lock").read_text().splitlines()
                if "==" in x and not x.startswith("#"))
    assert len(pins) == 47 and all(md.version(k) == v for k, v in pins.items())
    assert env["dependency_lock_sha256"] == run["environment"]["dependency_lock_sha256"]
    target = Path("data/s7-development/official-staging/F3_PREFLIGHT")
    assert not target.exists()
    assert subprocess.run(["git", "check-ignore", str(target / "manifests/experiment.json")]).returncode == 0
    cli = ["-m", "measure", "reproduce", "--profile", "core", "--purpose", "official",
           "--offline", "--data-dir", "data", "--output", target.as_posix(), "--dry-run"]
    received = subprocess.check_output([sys.executable, *cli])
    assert received == subprocess.check_output([sys.executable, *cli])
    assert not target.exists()
    plan = json.loads(received)
    assert plan == read(OLD / "core-dry-run.json")
    cfg = read("measure/scenarios.json")
    expected = set()
    for layer in ("sim", "db"):
        scope = cfg[layer]
        for tr, cap, scan, policy, repeat in itertools.product(
                scope["trace_ids"], scope.get("capacity_fractions", cfg["capacity_fractions"]),
                scope.get("scan_fractions", cfg["scan_fractions"]), scope["policies"], range(1, 6)):
            expected.add((f"{tr}-{layer}-c{round(100*cap):02d}-s{round(100*scan):02d}", policy, repeat))
    rows = plan["runs"]
    assert len(rows) == len(expected) == 380
    assert {(r["scenario_id"], r["policy"], r["repeat"]) for r in rows} == expected
    assert len({r["run_id"] for r in rows}) == 380
    descriptors = {d["scenario_id"]: d for d in read("data/scenarios.json")["descriptors"]}
    assert len(descriptors) == 26
    blocks = {}
    requests = Counter()
    for order, r in enumerate(rows):
        d = descriptors[r["scenario_id"]]
        assert r["workload_sha256"] == d["workload_sha256"] == sha(Path("data") / d["workload_path"])
        assert d["layer"] == r["layer"] and sum(d["phase_lengths"].values()) == r["request_count"]
        assert r["order"] == order and r["layer"] == ("sim" if order < 360 else "db")
        assert d["budget_bytes"] == r["budget_bytes"]
        blocks.setdefault(r["paired_block"], []).append(r)
        requests[r["layer"]] += r["request_count"]
    assert requests == {"sim": 21600000, "db": 240000}
    for group in blocks.values():
        first, second = group[:2]
        assert {first["policy"], second["policy"]} == {"lru_all", "lru_twohit"}
        assert [r["order"] for r in group] == list(range(first["order"], first["order"] + len(group)))
        assert len({(r["workload_sha256"], r["budget_bytes"]) for r in group}) == 1
        assert len(group) == 2 or group[2]["policy"] == "lfu_all"
    inputs = read(OLD / "input-audit.json")
    subprocess.run([sys.executable, "scripts/verify_prepared_data.py", "--data-dir", "data",
                    "--output", (OUT / "inputs.json").as_posix()], check=True)
    current = read(OUT / "inputs.json")
    for key in ("raw", "p02", "normalized_bases", "budgets", "workloads", "matched_controls"):
        assert current[key] == inputs[key], key
    assert all(r["matched_control_id"] == r["scenario_id"][:-2] + "00"
               for r in current["matched_controls"])
    hashes = {f: sha(f) for f in ("requirements.lock", "docker-compose.yml", "measure/scenarios.json",
              "data/acquisition.json", "data/manifest.json", "data/scenarios.json")}
    save("core-plan.json", plan)
    save("acceptance.json", dict(candidate=CANDIDATE, validated=TESTED, prior_main=MAIN,
         candidate_changes=changed, protected_paths=frozen, evidence_files_checked=len(f15),
         pilot_files_checked=len(pilot_files), historical_rc1_files_checked=len(rc1),
         coverage=coverage, source_fingerprint=fingerprint, sources=env["source_sha256"],
         hashes=hashes, canonical_core_plan_sha256=digest(canonical_json(plan)),
         cli=cli, identical_repetitions=2, staging_created=False, requests=requests,
         paired_blocks=len(blocks), python=env["python"],
         platform=env["platform"], machine=env["machine"], pins=pins))


if __name__ == "__main__":
    main()
