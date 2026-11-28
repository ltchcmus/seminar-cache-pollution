"""Regression expectations for completed evidence, using disposable local copies."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys

TAGGED = Path('results/pilot/s7-rc1')


def test_T001_recovery_claim_inputs():
    with (TAGGED/'claims.csv').open(encoding='utf8') as stream:
        claims=list(csv.DictReader(stream))
    with (TAGGED/'evaluation/recovery.csv').open(encoding='utf8') as stream:
        source=list(csv.DictReader(stream))
    missing=[]
    for claim in claims:
        if claim['metric']!='conditional_median' or float(claim['scan_fraction'])==0:
            continue
        required={r['control_path'] for r in source if r['scenario_id']==claim['scenario_id'] and r['policy']==claim['policy']}
        absent=required-set(json.loads(claim['source_artifact_paths']))
        if absent: missing.append((claim['claim_id'],sorted(absent)))
    assert not missing, missing


def test_T002_completed_figure_inventory(tmp_path):
    copy=tmp_path/'evidence'
    shutil.copytree('results/development/s6-db-parity',copy)
    # Use a complete evaluated tree that already carries the final receipt.
    if not (copy/'manifests/evaluation.json').exists():
        copy=tmp_path/'completed'
        shutil.copytree(TAGGED,copy)
    receipt=json.loads((copy/'manifests/evaluation.json').read_bytes())
    assert receipt['status']=='evaluated' and receipt['figures']>0
    mapping=copy/'figures/plot_data.json'
    assert mapping.is_file()
    mapping.unlink()
    proc=subprocess.run([sys.executable,'-m','measure','verify','--results',str(copy),'--profile','development'],capture_output=True,text=True)
    print('verify exit',proc.returncode,proc.stdout[-500:],proc.stderr[-500:])
    assert proc.returncode!=0, 'Completed figure mapping missing; the published claims reference this exact file.'
