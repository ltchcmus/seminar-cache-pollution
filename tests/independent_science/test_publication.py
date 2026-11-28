# Adapted from Thinh (oppaii230205) independent RC1 review; original retained under reviews/thinh.
"""Regression expectations for completed evidence, using disposable local copies."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

BUNDLE = Path(os.environ.get('THINH_PILOT', 'data/s7-development/f13/pilot with spaces'))


def test_T001_recovery_claim_inputs():
    with (BUNDLE/'claims.csv').open(encoding='utf8') as stream:
        claims=list(csv.DictReader(stream))
    with (BUNDLE/'evaluation/recovery.csv').open(encoding='utf8') as stream:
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
    shutil.copytree(BUNDLE,copy)
    receipt=json.loads((copy/'manifests/evaluation.json').read_bytes())
    assert receipt['status']=='evaluated' and receipt['figures']>0
    mapping=copy/'figures/plot_data.json'
    assert mapping.is_file()
    mapping.unlink()
    proc=subprocess.run([sys.executable,'-m','measure','verify','--results',str(copy),'--profile','development'],capture_output=True,text=True)
    print('verify exit',proc.returncode,proc.stdout[-500:],proc.stderr[-500:])
    assert proc.returncode!=0, 'Completed figure mapping missing; the published claims reference this exact file.'
