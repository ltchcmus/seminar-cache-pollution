"""S6 predetermined real development evidence, never the official matrix.

Run from repository root. Existing targets are refused; historical source epochs
are evaluated separately. No execution provenance is deduplicated or fabricated.
"""
import argparse
import hashlib
import json
from pathlib import Path
import secrets
import shutil

from cachepol.execution import REPO, environment, utc
from cachepol.storage import canonical_json, sha256_file, write_json
from measure import aggregate, plots, verify
from measure.runner import load_plan


def evaluate(root):
    aggregate.run(root); figures=plots.run(root);verify.run(root,profile='development')
    return dict(root=root.relative_to(REPO).as_posix(),verification=json.loads((root/'verification.json').read_text()),figures=len(figures))


def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('sim','import-db','evaluate'));p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    root=a.output.resolve()
    if a.mode=='evaluate':print(json.dumps(evaluate(root)));return
    if root.exists():raise FileExistsError('fresh output required')
    plan,ds=load_plan(REPO/'data','core')
    selected=[r for r in plan['runs'] if r['scenario_id'].startswith('cluster052-'+('sim' if a.mode=='sim' else 'db')+'-c05-') and ds[r['scenario_id']]['scan_fraction'] in (0,.25) and r['policy'] in ('lru_all','lru_twohit') and (a.mode=='sim' or r['repeat']==1)]
    plan.update(profile='paired-sim-development' if a.mode=='sim' else 'db-parity-development',runs=selected,total_runs=len(selected),total_requests=sum(r['request_count'] for r in selected),counts={'sim' if a.mode=='sim' else 'db':len(selected)})
    for i,r in enumerate(selected):r['order']=i
    plan_sha=hashlib.sha256(canonical_json(plan)).hexdigest()
    root.mkdir(parents=True)
    if a.mode=='sim':
        env=environment()
        write_json(root/'manifests/experiment.json',dict(experiment_schema_version=1,purpose='development',plan=plan,plan_sha256=plan_sha,environment=env,machine_session_id=secrets.token_hex(16),started_utc=utc(),selection='Predeclared primary c05 s00/s25 pair, five real repeats; no result-based selection.'))
        from cachepol.simulator import run
        for e in selected:
            d=ds[e['scenario_id']];run(d,REPO/'data'/d['workload_path'],e['policy'],e['repeat'],root)
            name=f"raw/sim/{e['run_id']}.json";s=root/name
            write_json(root/f"manifests/run_{e['order']:03d}.json",dict(order=e['order'],run_id=e['run_id'],status='ok',summary=name,summary_sha256=sha256_file(s),storage_sha256=sha256_file(s.with_suffix('')/'storage.json'),ended_utc=utc()))
            print(json.dumps(dict(completed=e['order']+1,total=len(selected),run_id=e['run_id'])),flush=True)
        write_json(root/'manifests/execution.json',dict(status='ok',planned_runs=len(selected),executed_runs=len(selected)))
    else:
        old=json.loads((REPO/'docs/s5/parity.json').read_text())['cases'];origins=[];env=None
        for e in selected:
            case=next(c for c in old if c['scenario_id']==e['scenario_id'] and c['policy']==e['policy'])
            original=REPO/case['output_path']/f"http/raw/db/{e['run_id']}.json"
            summary=json.loads(original.read_text());target=root/f"raw/db/{e['run_id']}.json";target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(original,target);shutil.copytree(original.with_suffix(''),target.with_suffix(''))
            origins.append(dict(original=original.relative_to(REPO).as_posix(),copied=target.relative_to(root).as_posix(),sha256=sha256_file(original)))
            if env is None:
                meta=summary['system_measurements'];env={k:meta[k] for k in ('commit','source_sha256','dependency_lock_sha256','dependencies','python','platform','machine','code_worktree_dirty')}
        write_json(root/'manifests/collection.json',dict(collection_version=1,purpose='development',plan=plan,plan_sha256=plan_sha,environment=env,origins=origins,imported_utc=utc(),limitation='Historical S5 full DB parity block, not a newly executed pre-registered experiment; no invented machine-session identifier.'))
    result=evaluate(root);write_json(REPO/'docs/s6'/f"{a.mode}_development.json",result);print(json.dumps(result))


if __name__=='__main__':main()
