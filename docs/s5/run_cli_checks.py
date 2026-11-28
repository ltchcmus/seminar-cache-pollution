"""Actual bounded CLI commands, preserving stdout/status without running core matrix."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
PY = ".venv/Scripts/python.exe"
receipts = []


def command(label, args, expected=0):
    started = time.perf_counter()
    result = subprocess.run([PY, "-m", "measure", *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    path = ROOT/f"docs/s5/{label}.txt"
    path.write_bytes(result.stdout.encode("utf-8"))
    receipt = dict(argv=[PY, "-m", "measure", *args], exit_code=result.returncode,
                   expected_exit_code=expected, elapsed_s=time.perf_counter()-started, output=path.relative_to(ROOT).as_posix())
    receipts.append(receipt)
    (ROOT/"docs/s5/cli_commands.json").write_bytes((json.dumps(receipts, indent=2)+"\n").encode())
    print(json.dumps(receipt), flush=True)
    if result.returncode != expected:
        raise RuntimeError(f"CLI check {label} failed; inspect retained stdout")
    return result.stdout


command("prepare_default", ["prepare"])
command("prepare_clean", ["prepare", "--data-dir", "data/s5-development/prepared", "--offline", "--import-cache", "data"])
target = ROOT/"data/s5-development/prepared"
files = [*target.glob("normalized/*.csv"), *target.glob("workloads/*.csv"), target/"manifest.json", target/"scenarios.json"]
before = {p.relative_to(target).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
command("prepare_reuse", ["prepare", "--data-dir", "data/s5-development/prepared", "--offline"])
assert before == {p.relative_to(target).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
assert all(hashlib.sha256((ROOT/"data"/name).read_bytes()).hexdigest() == digest for name, digest in before.items())
(ROOT/"docs/s5/prepare_equivalence.json").write_bytes((json.dumps(dict(scientific_files=before, identical_across_roots=True, identical_after_reuse=True), indent=2)+"\n").encode())
plan = json.loads(command("dry_run", ["reproduce", "--profile", "core", "--dry-run", "--output", "data/s5-development/dryrun-must-not-exist"]))
assert plan["counts"] == dict(sim=360, db=20) and not (ROOT/"data/s5-development/dryrun-must-not-exist").exists()
(ROOT/"docs/s5/plan.json").write_bytes((json.dumps(plan, sort_keys=True, separators=(",", ":"))+"\n").encode())
bad = ROOT/"data/s5-development/bad-cache/raw"
bad.mkdir(parents=True)
content = bytearray((ROOT/"data/raw/cluster052.prefix").read_bytes())
content[0] ^= 1
(bad/"cluster052.prefix").write_bytes(content)
command("bad_checksum", ["prepare", "--offline", "--data-dir", "data/s5-development/bad-prepared", "--import-cache", "data/s5-development/bad-cache"], expected=1)
command("s6_verify", ["verify", "--results", "results"], expected=3)
command("s6_aggregate", ["aggregate", "--results", "results"], expected=3)
command("development_execution", ["reproduce", "--profile", "development", "--purpose", "development", "--offline",
                                 "--data-dir", "data/s5-development/prepared", "--output", "data/s5-development/execution-01"])
print("CLI prepare/new-root/reuse/checksum/dry-run/explicit-S6-failure/development execution checks complete.", flush=True)
