"""Separate arithmetic over completed development logs; no evaluation helpers."""
import csv
import gzip
import json
import math
import hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def load(path):return json.loads(path.read_text(encoding='utf-8'))


def csvrows(path):
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))


def main():
    checks=[];parity=[]
    for name in ('paired-sim-01','db-import-01'):
        root=ROOT/'data/s6-development'/name
        exported=csvrows(root/'evaluation/per_run_metrics.csv');recovery=csvrows(root/'evaluation/recovery.csv')
        runlist=[]
        for p in (root/'raw').rglob('run_*.json'):
            r=load(p);n=hits=reads=0;lat=[]
            with gzip.open(root/r['request_log'],'rt',encoding='utf-8') as f:
                for line in f:
                    q=json.loads(line)
                    if q['phase']=='warmup':continue
                    n+=1;hits+=q['hit']
                    if r['layer']=='db':reads+=q['db_select_attempted'];lat.append(q['latency_ms'])
            selected={v['metric']:v['value'] for v in exported if v['scenario_id']==r['scenario_id'] and v['policy']==r['policy'] and int(v['repeat'])==r['repeat']}
            assert int(selected['request_count'])==n and float(selected['hit_rate'])==hits/n
            if lat:
                lat.sort()
                for pct in (50,95,99):assert float(selected[f'latency_p{pct}_ms'])==lat[math.ceil(pct/100*len(lat))-1]
                assert int(selected['db_select_attempts'])==reads
            windows=load(p.with_suffix('')/'windows.json')['windows']
            runlist.append((r,windows))
            checks.append(dict(root=name,scenario=r['scenario_id'],policy=r['policy'],repeat=r['repeat'],measured_requests=n,hits=hits,actual_select_attempts=reads if lat else None,nearest_rank_checked=bool(lat)))
        for r,w in runlist:
            control=next(cw for cr,cw in runlist if cr['policy']==r['policy'] and cr['repeat']==r['repeat'] and cr['scenario']['scan_fraction']==0)
            end=None
            for j in range(2,30):
                if all(w[i]['hits'] >= .95*control[i]['hits'] for i in (j-2,j-1,j)):
                    end=w[j]['end_offset_exclusive'];break
            row=next(v for v in recovery if v['scenario_id']==r['scenario_id'] and v['policy']==r['policy'] and int(v['repeat'])==r['repeat'])
            assert (int(row['recovery_requests']) if row['recovery_requests'] else None)==end
            assert row['status']==('recovered' if end else 'censored')
        if name.startswith('paired'):
            summary=csvrows(root/'summary.csv')
            count_rows=[r for r in summary if r['metric'] in ('hits','misses','request_count','modeled_backend_reads')]
            assert len(count_rows)==16 and all(r['n']=='5' and float(r['spread'])==0 for r in count_rows)
        else:
            for case in load(ROOT/'docs/s5/parity.json')['cases']:
                model=ROOT/case['output_path']/'model'
                actual=root/f"raw/db/{case['scenario_id']}/{case['policy']}/run_1"
                model_path=model/'requests.jsonl.gz';actual_path=actual/'requests.jsonl.gz'
                with gzip.open(model_path,'rt') as left,gzip.open(actual_path,'rt') as right:
                    count=0
                    for a,b in __import__('itertools').zip_longest(left,right):
                        assert a is not None and b is not None
                        aa,bb=json.loads(a),json.loads(b)
                        assert all(aa[k]==bb[k] for k in ('seq','phase','key','size_bytes','is_scan','hit'))
                        count+=1
                assert count==12000 and load(model/'snapshots.json')==load(actual/'snapshots.json')
                parity.append(dict(scenario=case['scenario_id'],policy=case['policy'],requests=count,model_scope='FIXTURE_ONLY DB-length simulator adapter, not a core SIM descriptor',model_log=model_path.relative_to(ROOT).as_posix(),model_log_sha256=hashlib.sha256(model_path.read_bytes()).hexdigest(),http_log=actual_path.relative_to(ROOT).as_posix()))
    result=dict(status='passed',independent_raw_checks=len(checks),matched_recovery_checks=len(checks),checks=checks,simulator_http_parity=parity,official=False)
    (ROOT/'docs/s6/oracles.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='checks'}))


if __name__=='__main__':main()
