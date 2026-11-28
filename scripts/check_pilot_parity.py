"""S7 real pilot versus DB-length simulator adapter; never latency parity."""
import argparse
import gzip
import hashlib
import itertools
import json
from pathlib import Path

from cachepol.simulator import _execute_replay, _input_provenance, _read_requests
from cachepol.storage import write_json, sha256_file


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results',type=Path,required=True)
    parser.add_argument('--models',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.models.exists():raise FileExistsError('preserve existing model evidence; use a new root')
    checks=[]
    for p in sorted((args.results/'raw/db').rglob('run_1.json')):
        actual=json.loads(p.read_text(encoding='utf-8'));d=actual['scenario'];policy=actual['policy']
        workload=Path('data')/d['workload_path'];_,control=_input_provenance(d,workload)
        folder=args.models/d['scenario_id']/policy
        model=_execute_replay(d,_read_requests(workload,d),policy,1,folder,fixture_only=True,matched_control=control)
        count=0
        with gzip.open(folder/'requests.jsonl.gz','rt',encoding='utf-8') as a,gzip.open(p.with_suffix('')/'requests.jsonl.gz','rt',encoding='utf-8') as b:
            for left,right in itertools.zip_longest(a,b):
                assert left is not None and right is not None
                x,y=json.loads(left),json.loads(right)
                assert all(x[k]==y[k] for k in ('seq','phase','key','size_bytes','is_scan','hit'))
                assert y['status']==200 and y['db_select_attempted']==y['db_select_ok']==(not y['hit'])
                count+=1
        assert count==12000
        assert json.loads((folder/'snapshots.json').read_text(encoding='utf-8'))==json.loads((p.with_suffix('')/'snapshots.json').read_text(encoding='utf-8'))
        assert json.loads((folder/'windows.json').read_text(encoding='utf-8'))['windows']==json.loads((p.with_suffix('')/'windows.json').read_text(encoding='utf-8'))['windows']
        for phase in ('warmup','pre','scan','post'):
            x,y=model['phase_summaries'][phase],actual['phase_summaries'][phase]
            for key in ('request_count','hits','misses','admissions','rejects','resident_evictions','ghost_evictions','evicted_bytes','ghost_evicted_bytes','peak_logical_bytes'):
                assert x[key]==y[key],key
            assert x['modeled_backend_reads']==y['db_select_attempts']==y['db_select_ok']
        checks.append(dict(scenario_id=d['scenario_id'],policy=policy,requests=count,workload_sha256=d['workload_sha256'],budget_bytes=d['budget_bytes'],http_summary=p.as_posix(),http_sha256=sha256_file(p),model_requests=(folder/'requests.jsonl.gz').as_posix(),model_log_sha256=sha256_file(folder/'requests.jsonl.gz'),parity='PASS',latency_parity='not applicable'))
    assert len(checks)==4
    write_json(args.output,dict(status='PASS',purpose='pilot',cases=checks,scope='Four DB-length fixture adapters; not core SIM runs or official results.'))
    print(json.dumps(dict(status='PASS',cases=len(checks),requests=sum(c['requests'] for c in checks))))


if __name__=='__main__':main()
