"""S4 scope/security/evidence review; no database writes or workload execution."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
START = "847b6723751886ca638bed576a673b10fa15d2df"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


freeze = json.loads((ROOT/"docs/s01/freeze_manifest.json").read_text(encoding="utf-8"))
for name, expected in freeze["artifacts_sha256"].items():
    if name != "README.md":
        assert digest(ROOT/name) == expected, name
# User S4 explicitly requires updated README setup/run instructions. Keep its
# scientific question and comparison paragraphs, preserve historical inventory.
old_readme = git("show", f"{START}:README.md").decode("utf-8").splitlines()
new_readme = (ROOT/"README.md").read_text(encoding="utf-8").splitlines()
assert old_readme[:5] == new_readme[:5]
protected = git("ls-tree", "-r", "--name-only", START, "tests", "src/cachepol", "measure", "data",
                "requirements.in", "requirements.lock", "docs/schemas", "docs/s01/freeze_manifest.json").decode().splitlines()
for name in protected:
    assert (ROOT/name).read_bytes() == git("show", f"{START}:{name}"), name
files = git("ls-files", "--cached", "--others", "--exclude-standard").decode().splitlines()
password = next(line.partition("=")[2] for line in (ROOT/".env").read_text().splitlines()
                if line.startswith("CACHEPOL_DB_PASSWORD="))
assert len(password) >= 32 and git("check-ignore", ".env").strip() == b".env"
patterns = [re.compile(p) for p in (r"AKIA[0-9A-Z]{16}", r"gh[pousr]_[A-Za-z0-9]{36,}",
            r"github_pat_[A-Za-z0-9_]{50,}", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", r"sk-[A-Za-z0-9]{32,}")]
findings = []
for name in files:
    path = ROOT/name
    if (set(path.parts) & {".venv", "venv", "__pycache__", "node_modules"}
            or path.name == ".env" or path.suffix == ".pyc" or path.stat().st_size > 1024*1024
            or name.startswith(("data/raw/", "data/normalized/", "data/workloads/", "data/s4-development/"))):
        findings.append(dict(path=name, reason="private/large/environment artifact"))
    content = path.read_text(encoding="utf-8", errors="replace")
    if password in content or any(pattern.search(content) for pattern in patterns):
        findings.append(dict(path=name, reason="credential/private-key pattern"))
assert not findings, findings
suite = ET.parse(ROOT/"docs/s4/final.xml").getroot().find("testsuite")
assert suite.attrib["tests"] == "579" and all(suite.attrib[k] == "0" for k in ("errors", "failures", "skipped"))
focused = ET.parse(ROOT/"docs/s4/focused.xml").getroot()
counts = Counter(case.attrib["classname"] for case in focused.iter("testcase"))
assert counts == {"tests.test_db": 30, "tests.test_service": 34, "tests.test_service_integration": 22}
assert any(p.attrib.get("value") == "42P01" for p in focused.iter("property"))
development = json.loads((ROOT/"docs/s4/development.json").read_text(encoding="utf-8"))
for name, expected in development["source_sha256"].items():
    assert digest(ROOT/"src/cachepol"/name) == expected
assert digest(ROOT/"docker-compose.yml") == development["compose_sha256"]
assert development["seed"]["verified_rows"] == 6896 and development["seed"]["inserted_rows"] == 0
assert len({c["prewarm"]["content_sha256"] for c in development["cases"]}) == 1
for case in development["cases"]:
    assert case["postgres_after"]["calls"]-case["postgres_before"]["calls"] == case["independent_sql_calls"]
    assert case["independent_sql_calls"] == case["final_stats"]["db_select_ok"] == case["final_stats"]["misses"]
    assert case["oracle"] == case["parity"] == "PASS"
    if case["evidence_class"] == "FIXTURE_ONLY":
        assert all(r["postgres_statement_calls_delta"] == int(not r["hit"]) for r in case["responses"])
report = dict(stage="S4", starting_sha=START, frozen_scientific_artifacts_unchanged=7,
              authorized_readme_change=dict(reason="User S4 requires actual setup/run instructions; scientific intro unchanged",
                                            prior_sha256=freeze["artifacts_sha256"]["README.md"], actual_sha256=digest(ROOT/"README.md")),
              historical_freeze_manifest="unchanged", protected_baseline_files=len(protected),
              publication_files_scanned=len(files), security_findings=findings,
              full_tests=579, s4_unit_tests=64, real_postgres_http_integration_tests=22,
              sqlstate="42P01", development_cases=8, development_http_requests=310,
              uniform_database_prewarm="PASS", current_source_fingerprints="PASS", official_runs=0, verdict="PASS")
(ROOT/"docs/s4/review.json").write_bytes((json.dumps(report, indent=2)+"\n").encode("utf-8"))
print(json.dumps(report, indent=2))
