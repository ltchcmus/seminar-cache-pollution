"""Compact fixture-only actual replay/oracle evidence; no core descriptor bypass."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cachepol import simulator as sim
from tests.simulator_support import POLICIES, cross_check, fixture, read_json, read_log


cases = []
with tempfile.TemporaryDirectory(prefix="s3-fixture-evidence-") as temporary:
    root = Path(temporary)
    assert root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    for name in POLICIES:
        path = ROOT/"tests/fixtures/workload.csv"
        scenario = dict(scenario_id="original-fixture", budget_bytes=2500, ghost_fraction=.1,
                        recovery_window=2, phase_lengths=dict(warmup=2, pre=2, scan=2, post=4),
                        workload_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        requests = sim._read_requests(path, scenario, fixture=True)
        folder = root/"original"/name
        result = sim._execute_replay(scenario, requests, name, 1, folder, fixture_only=True)
        original = scenario, requests, folder, result
        counter = fixture(root/"counterexample"/name, dict(warmup=list("aa"), pre=list("bb"),
                          scan=list("aa"), post=list("bb")), budget=2200, policy=name)
        for label, args in (("original", original), ("aabbaabb", counter)):
            scenario, requests, folder, result = args
            cross_check(*args, name)
            cases.append(dict(fixture=label, fixture_only=True, policy=name, budget_bytes=scenario["budget_bytes"],
                              input_sha256=scenario["workload_sha256"],
                              hit_sequence=[r["hit"] for r in read_log(folder/"requests.jsonl.gz")],
                              scientific=result["scientific"], snapshots=read_json(folder/"snapshots.json"),
                              independent_oracle="PASS: every outcome, mutation, scalar, phase peak and snapshot"))
output = dict(stage="S3", evidence_class="FIXTURE_ONLY", cases=cases)
(ROOT/"docs/s3/fixtures.json").write_bytes((json.dumps(output, sort_keys=True, separators=(",", ":"))+"\n").encode("utf-8"))
print(json.dumps([dict(fixture=c["fixture"], policy=c["policy"],
                       misses=c["scientific"]["totals"]["all"]["misses"],
                       measured_misses=c["scientific"]["totals"]["measured"]["misses"])
                  for c in cases], indent=2))
