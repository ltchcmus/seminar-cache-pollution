"""S5 read-only publication review plus compact operational handoff capture."""
import ast
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

from cachepol.evidence import verify
from cachepol.trace import verify_prefix, SOURCES, DataError

ROOT = Path(__file__).resolve().parents[2]
START = "79395718399a4a2d7890fa07881b3a5ae56c4084"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def function(source, name):
    return ast.dump(next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name), include_attributes=False)


freeze = load(ROOT/"docs/s01/freeze_manifest.json")
for name, expected in freeze["artifacts_sha256"].items():
    if name != "README.md": assert digest(ROOT/name) == expected, name
assert git("show", f"{START}:README.md").decode().splitlines()[:5] == (ROOT/"README.md").read_text(encoding="utf-8").splitlines()[:5]
protected = git("ls-tree", "-r", "--name-only", START, "tests", "requirements.in", "requirements.lock", "data", "measure/scenarios.json",
                "docker-compose.yml", ".env.example", "src/cachepol/policies.py", "src/cachepol/trace.py", "src/cachepol/workload.py",
                "src/cachepol/db.py", "src/cachepol/service.py", "src/cachepol/payloads.py", "src/cachepol/storage.py", "src/cachepol/contracts.py").decode().splitlines()
for name in protected: assert (ROOT/name).read_bytes() == git("show", f"{START}:{name}"), name
old_sim = git("show", f"{START}:src/cachepol/simulator.py").decode()
new_sim = (ROOT/"src/cachepol/simulator.py").read_text(encoding="utf-8")
for name in ("_execute_replay", "_read_requests", "_retention", "_rates", "_check_scalars"):
    assert function(old_sim, name) == function(new_sim, name), name
assert function(git("show", f"{START}:scripts/local_db.py").decode(), "seed_items") == function((ROOT/"src/cachepol/seeding.py").read_text(), "seed_items")
suite = ET.parse(ROOT/"docs/s5/final.xml").getroot().find("testsuite")
assert suite.attrib["tests"] == "632" and all(suite.attrib[k] == "0" for k in ("errors", "failures", "skipped"))
counts = Counter(c.attrib["classname"] for c in suite.iter("testcase"))
assert counts["tests.test_driver"] == 26 and counts["tests.test_cli"] == 23 and counts["tests.test_benchmark_integration"] == 4
parity = load(ROOT/"docs/s5/parity.json")
assert len(parity["cases"]) == 4 and all(c["requests"] == 12000 and c["parity"] == "PASS" for c in parity["cases"])
for case in parity["cases"]:
    bundle = ROOT/case["output_path"]/f"http/raw/db/{case['scenario_id']}/{case['policy']}/run_1"
    verify(bundle)
    summary = load(bundle.with_suffix(".json"))
    for name, expected in summary["system_measurements"]["source_sha256"].items():
        assert digest(ROOT/name) == expected, name
    assert sum(p["calls_delta"] for p in case["independent_sql"].values()) == case["actual_select_ok"] == case["modeled_misses"]
old_case = load(ROOT/"docs/s5/parity_631.json")["cases"][0]
old_bundle = ROOT/old_case["output_path"]/f"http/raw/db/{old_case['scenario_id']}/{old_case['policy']}/run_1"
old_environment = load(old_bundle.with_suffix(".json"))["system_measurements"]
for name, expected in old_environment["source_sha256"].items():
    original = ROOT/"docs/s5/runner_before_status_guard.txt" if name == "measure/runner.py" else ROOT/name
    assert digest(original) == expected, name
plan = load(ROOT/"docs/s5/plan.json")
assert plan["total_runs"] == 380 and plan["counts"] == dict(sim=360, db=20)
assert set(Counter((r["scenario_id"], r["policy"]) for r in plan["runs"]).values()) == {5}
assert not (ROOT/"data/s5-development/dryrun-must-not-exist").exists()
assert load(ROOT/"docs/s5/prepare_equivalence.json")["identical_across_roots"]
try:
    verify_prefix(ROOT/"data/s5-development/bad-cache/raw/cluster052.prefix", SOURCES["cluster052"])
    raise AssertionError("intentionally corrupted prefix accepted")
except DataError as error:
    checksum_rejection = str(error)
    assert "SHA256" in checksum_rejection
experiment_root = ROOT/"data/s5-development/execution-02"
experiment = load(experiment_root/"manifests/experiment.json")
execution = load(experiment_root/"manifests/execution.json")
assert execution["status"] == "ok" and execution["executed_runs"] == experiment["plan"]["total_runs"] == 2
assert execution["scientific_verification"] == "pending_S6" and experiment["purpose"] == "development"
for name, expected in experiment["environment"]["source_sha256"].items(): assert digest(ROOT/name) == expected
receipts = [load(p) for p in sorted((experiment_root/"manifests").glob("run_*.json"))]
previous = datetime.fromisoformat(experiment["started_utc"])
durations = []
for receipt in receipts:
    assert digest(experiment_root/receipt["summary"]) == receipt["summary_sha256"]
    bundle = (experiment_root/receipt["summary"]).with_suffix("")
    assert digest(bundle/"storage.json") == receipt["storage_sha256"]
    verify(bundle)
    ended = datetime.fromisoformat(receipt["ended_utc"])
    durations.append(dict(run_id=receipt["run_id"], operational_utc_elapsed_s=(ended-previous).total_seconds()))
    previous = ended
files = git("ls-files", "--cached", "--others", "--exclude-standard").decode().splitlines()
password = next(line.partition("=")[2] for line in (ROOT/".env").read_text().splitlines() if line.startswith("CACHEPOL_DB_PASSWORD="))
patterns = [re.compile(p) for p in (r"AKIA[0-9A-Z]{16}", r"gh[pousr]_[A-Za-z0-9]{36,}",
            r"github_pat_[A-Za-z0-9_]{50,}", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", r"sk-[A-Za-z0-9]{32,}")]
findings = []
for name in files:
    path = ROOT/name
    text = path.read_text(encoding="utf-8", errors="replace")
    if (password in text or any(p.search(text) for p in patterns) or path.stat().st_size > 1024*1024
            or set(path.parts) & {".venv", "venv", "__pycache__", "node_modules"} or path.name == ".env"
            or name.startswith(("data/raw/", "data/normalized/", "data/workloads/", "data/s5-development/"))):
        findings.append(name)
assert not findings, findings
report = dict(stage="S5", starting_sha=START, unchanged_scientific_artifacts=7, authorized_readme_operational_update=True,
              protected_baseline_files=len(protected), unchanged_s3_scientific_helpers=5, s4_seed_adapter_extraction="AST identical",
              full_tests=632, s5_tests=53, full_db_parity_cases=4, full_db_parity_requests=48000,
              current_source_fingerprints="PASS", storage_integrity="PASS", core_runs=380, checksum_rejection=checksum_rejection,
              intermediate_source_preservation="old runner bytes match recorded pre-guard fingerprint; other source files unchanged",
              development_execution=execution, development_run_durations=durations,
              updated_sim_runtime_estimate_s=360*durations[0]["operational_utc_elapsed_s"],
              runtime_estimate_method="one fixed S5 SIM condition receipt UTC wall interval including storage checks, extrapolated360x; not monotonic replay latency/pilot guarantee",
              publication_files_scanned=len(files), security_findings=findings, official_runs=0, verdict="PASS")
(ROOT/"docs/s5/review.json").write_bytes((json.dumps(report, indent=2)+"\n").encode())
print(json.dumps(report, indent=2))
