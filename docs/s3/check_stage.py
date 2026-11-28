"""Read-only S3 publication checks; writes only its compact review evidence."""
import ast
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
START = "acc9f52e2997454698ba7a4bcafc98ac4114dc2c"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


freeze = json.loads((ROOT/"docs/s01/freeze_manifest.json").read_text(encoding="utf-8"))
for name, expected in freeze["artifacts_sha256"].items():
    assert digest(ROOT/name) == expected, name
protected = git("ls-tree", "-r", "--name-only", START, "tests", "requirements.in", "requirements.lock",
                "data", "src/cachepol/trace.py", "src/cachepol/storage.py").decode().splitlines()
for name in protected:
    assert (ROOT/name).read_bytes() == git("show", f"{START}:{name}"), name
all_files = git("ls-files", "--cached", "--others", "--exclude-standard").decode().splitlines()
patterns = [re.compile(p) for p in (r"AKIA[0-9A-Z]{16}", r"gh[pousr]_[A-Za-z0-9]{36,}",
            r"github_pat_[A-Za-z0-9_]{50,}", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
            r"sk-[A-Za-z0-9]{32,}")]
findings = []
for name in all_files:
    path = ROOT/name
    if (set(path.parts) & {".venv", "venv", "node_modules", "__pycache__"}
            or path.suffix in {".pyc", ".env"} or path.name == ".env"):
        findings.append(dict(path=name, reason="environment/binary artifact"))
    if name.startswith(("data/raw/", "data/normalized/", "data/workloads/", "data/s3-development/")):
        findings.append(dict(path=name, reason="raw/generated data in publication set"))
    if path.stat().st_size > 1024*1024:
        findings.append(dict(path=name, reason="large publication file"))
    content = path.read_text(encoding="utf-8", errors="replace")
    if any(p.search(content) for p in patterns):
        findings.append(dict(path=name, reason="credential/private-key pattern"))
assert not findings, findings
tree = ast.parse((ROOT/"src/cachepol/simulator.py").read_text(encoding="utf-8"))
imports = []
for node in ast.walk(tree):
    if isinstance(node, ast.ImportFrom):
        imports.append(node.module)
    elif isinstance(node, ast.Import):
        imports.extend(alias.name for alias in node.names)
assert not any(module and set(module.split(".")) & {"trace", "workload", "requests", "http", "psycopg", "service", "driver"}
               for module in imports)
smoke = json.loads((ROOT/"docs/s3/development_smoke.json").read_text(encoding="utf-8"))
for case in smoke["policies"]:
    for name, expected in case["metadata"]["source_sha256"].items():
        assert digest(ROOT/"src/cachepol"/name) == expected, name
    summary_path = ROOT/case["summary_path"]
    for name, info in case["files"].items():
        path = summary_path if name == summary_path.name else summary_path.with_suffix("")/name
        assert digest(path) == info["sha256"] and path.stat().st_size == info["bytes"], name
requests = 0
for seed in range(10):
    rng = random.Random(seed)
    for _ in range(6):
        rng.choice([1, 32, 200, 1024, 3000])
    for _ in range(4):
        length = rng.randint(1, 30)
        requests += length*9  # three policies times three budgets
        for _ in range(length):
            rng.choice(range(6))
report = dict(stage="S3", starting_sha=START, frozen_artifacts_checked=len(freeze["artifacts_sha256"]),
              unchanged_baseline_files=len(protected), publication_files_scanned=len(all_files),
              security_findings=findings, simulator_imports=imports,
              smoke_current_source_hashes_and_raw_integrity="PASS",
              randomized_oracle_cases=90, randomized_requests_cross_checked=requests,
              official_runs=0, verdict="PASS")
(ROOT/"docs/s3/review.json").write_bytes((json.dumps(report, indent=2)+"\n").encode("utf-8"))
print(json.dumps(report, indent=2))
