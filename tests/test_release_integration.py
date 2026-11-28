"""S7 integration regressions; no official workload execution."""
import json
from pathlib import Path
import subprocess
import sys
from measure.runner import load_plan, REPO
from measure.verify import expected


def test_s7_pilot_contains_both_controls_and_pairs():
    plan, descriptors=load_plan(REPO/'data','pilot-paired')
    identities={(r['layer'],r['scenario_id'],r['policy'],r['repeat']) for r in plan['runs']}
    assert len(identities)==8 and plan['counts']=={'sim':4,'db':4}
    assert plan['total_requests']==288000
    assert {descriptors[r['scenario_id']]['scan_fraction'] for r in plan['runs']}=={0,.25}
    assert {r['policy'] for r in plan['runs']}=={'lru_all','lru_twohit'}
    config=json.loads((REPO/'measure/scenarios.json').read_text())
    assert identities==expected('pilot-paired',descriptors,config)
    assert load_plan(REPO/'data','core')[0]['total_runs']==380
    assert load_plan(REPO/'data','pilot')[0]['total_runs']==7


def test_pilot_dry_run_cli_is_read_only(tmp_path):
    p=subprocess.run([sys.executable,'-m','measure','reproduce','--profile','pilot-paired','--dry-run'],cwd=REPO,capture_output=True,text=True)
    assert p.returncode==0,p.stderr
    assert json.loads(p.stdout)['total_runs']==8
