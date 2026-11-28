# Adapted from Thinh (oppaii230205) independent RC1 review; original retained under reviews/thinh.
"""Audit a completed pilot from raw bytes, its input CSV and the frozen rules."""
import csv
import gzip
import hashlib
import json
import math
import os
from collections import Counter
from functools import lru_cache
from itertools import groupby
from pathlib import Path

import pytest
from tests.independent_science.reference import Reference

ROOT=Path(os.environ.get('THINH_PILOT','data/s7-development/f13/pilot with spaces'))
POLICIES=['lru_all','lru_twohit']
PHASES=['warmup','pre','scan','post']


def rows(path):
    with path.open(encoding='utf8',newline='') as stream:
        return list(csv.DictReader(stream))


def read(path):
    return json.loads(path.read_bytes())


@lru_cache
def replay(layer,scan,policy):
    scenario=f'cluster052-{layer}-c05-s{scan:02}'
    folder=ROOT/'raw'/layer/scenario/policy/'run_1'
    summary=read(folder.with_suffix('.json'))
    workload=Path('data/workloads')/f'cluster052-{layer}-s{scan:02}.csv'
    assert hashlib.sha256(workload.read_bytes()).hexdigest()==summary['workload_sha256']
    inputs=rows(workload)
    width=1000 if layer=='sim' else 200
    budget=1466625 if layer=='sim' else 360473
    assert summary['budget_bytes']==budget
    oracle=Reference(policy,budget)
    raw_to_run=folder.with_suffix('.json').relative_to(ROOT).as_posix()
    export={r['metric']:r['value'] for r in rows(ROOT/'evaluation/per_run_metrics.csv') if r['raw_path']==raw_to_run}
    hot_freq=Counter(r['key'] for r in inputs if r['phase']=='pre')
    hot=set(sorted(hot_freq,key=lambda k:(-hot_freq[k],k))[:math.ceil(len(hot_freq)/100)])
    windows=[]; measured=[]; latencies=[]; durations=[]; prior=set()
    snapshots=read(folder/'snapshots.json')
    metrics=read(folder/'metrics.json')
    hot_result=metrics.get('scientific',metrics)['hot_set']
    assert set(hot_result['hot_keys'])==hot
    with gzip.open(folder/'requests.jsonl.gz','rt',encoding='utf8') as stream:
        records=map(json.loads,stream)
        seq=0
        for phase,group in groupby(records,key=lambda row:row['phase']):
            peak=oracle.used+oracle.markers
            hits=[]
            for record in group:
                source=inputs[seq]
                assert (record['seq'],record['phase'],record['key'],record['size_bytes'])==(seq,source['phase'],source['key'],1024)
                hit=oracle.request(source['key'],1024)
                assert record['hit'] is hit
                hits.append(hit)
                peak=max(peak,oracle.used+oracle.markers)
                if layer=='db':
                    assert record['status']==200 and record['db_select_attempted'] is (not hit) and record['db_select_ok'] is (not hit)
                    elapsed=(record['end_ns']-record['start_ns'])/1e6
                    assert record['latency_ms']==pytest.approx(elapsed)
                    if phase!='warmup': latencies.append(elapsed)
                else:
                    for name in ('latency_ms','db_select_attempted','db_select_ok','http_roundtrip_ms'):
                        assert record[name] is None and record['unavailable_reasons'][name]
                seq+=1
            p=summary['phase_summaries'][phase]
            assert (len(hits),sum(hits),len(hits)-sum(hits))==(p['request_count'],p['hits'],p['misses'])
            assert p['peak_logical_bytes']==peak
            close=snapshots['after_'+phase]
            assert set(close['resident_keys'])==set(oracle.resident) and set(close['ghost_keys'])==set(oracle.ghost)
            if layer=='db':
                sql=read(folder/'sql.json')[phase]
                assert sql['after']['calls']-sql['before']['calls']==p['misses']
            if phase=='warmup': continue
            if phase=='pre': prior=hot.intersection(oracle.resident)
            expected=hot.intersection(oracle.resident)
            boundary=hot_result['boundaries'][phase]
            assert set(boundary['present_hot_keys'])==expected
            assert boundary['retention_denominator']==len(prior)
            assert boundary['retained_fraction']==(len(prior & expected)/len(prior) if prior else None)
            measured+=hits
            if layer=='db':
                durations.append((p['wall_end_ns']-p['wall_start_ns'])/1e9)
            if phase=='post':
                windows=[sum(hits[i:i+width]) for i in range(0,len(hits),width)]
    assert seq==len(inputs) and len(measured)==50*width
    misses=len(measured)-sum(measured); rate=misses*1000/len(measured)
    assert float(export['request_count'])==len(measured) and float(export['successes'])==len(measured)
    assert float(export['errors'])==0
    assert float(export['hits'])==sum(measured) and float(export['misses'])==misses
    assert float(export['byte_hit_rate'])==float(export['hit_rate'])==sum(measured)/len(measured)
    name='db_select_attempts_per_1000' if layer=='db' else 'modeled_backend_reads_per_1000'
    assert float(export[name])==pytest.approx(rate)
    if layer=='db':
        assert summary['measured_wall_s']==pytest.approx(sum(durations))
        assert float(export['throughput_rps'])==pytest.approx(len(measured)/sum(durations))
        latencies.sort()
        for q in (50,95,99): assert float(export[f'latency_p{q}_ms'])==pytest.approx(latencies[(len(latencies)*q+99)//100-1])
    print(scenario,policy,'total',seq,'measured',len(measured),'misses',misses,'reads/1000',rate)
    return windows


@pytest.mark.parametrize('layer',['db','sim'])
@pytest.mark.parametrize('scan',[0,25])
@pytest.mark.parametrize('policy',POLICIES)
def test_T16_raw_replay_and_recovery(layer,scan,policy):
    current=replay(layer,scan,policy)
    control=replay(layer,0,policy)
    width=200 if layer=='db' else 1000
    ok=[100*h>=95*c for h,c in zip(current,control,strict=True)]
    end=next(((i+3)*width for i in range(28) if all(ok[i:i+3])),None)
    row=next(r for r in rows(ROOT/'evaluation/recovery.csv') if r['policy']==policy and r['layer']==layer and float(r['scan_fraction'])==scan/100)
    assert row['recovery_requests']==('' if end is None else str(end))
    assert row['recovery_censored']==str(end is None)
    assert json.loads(row['zero_control_windows'])==[i for i,c in enumerate(control) if not c]


def test_T26_fairness():
    envs=set(); inputs=set(); services=set(); disks=set()
    for path in (ROOT/'raw/db').glob('*/*/run_1.json'):
        r=read(path); side=path.with_suffix('')
        receipt=read(side/'lifecycle.json'); pre=receipt['prewarm']
        envs.add((r['commit'],r['config_sha256'],r['system_measurements']['machine_session_id']))
        inputs.add((pre['rows'],pre['payload_bytes'],pre['content_sha256']))
        http=receipt['http_configuration']
        services.add(json.dumps(http,sort_keys=True))
        assert http['concurrency']==1 and http['retries']==0 and r['offered_rps'] is None
        assert receipt['empty_after_prewarm']['resident_keys']==[] and receipt['empty_after_prewarm']['ghost_keys']==[]
        disks.add(read(side/'database_setup.json')['seed']['verified_rows'])
    assert len(envs)==len(inputs)==len(services)==1 and disks=={6896}


def test_T23_paired_exports():
    observed={(r['raw_path'],r['metric']):r['value'] for r in rows(ROOT/'evaluation/per_run_metrics.csv')}
    for pair in rows(ROOT/'evaluation/paired_comparisons.csv'):
        a=observed[pair['baseline_path'],pair['metric']]
        b=observed[pair['change_path'],pair['metric']]
        assert (a,b)==(pair['baseline'],pair['change'])
        if not a or not b:
            assert pair['delta']==''
            continue
        a,b=float(a),float(b)
        assert float(pair['delta'])==pytest.approx(b-a)
        if a: assert float(pair['reduction_pct'])==pytest.approx((a-b)*100/a)
        else: assert pair['reduction_pct']==''


def test_T30_claim_values():
    tables={}; ids=set()
    for c in rows(ROOT/'claims.csv'):
        assert c['claim_id'] not in ids
        ids.add(c['claim_id'])
        name=c['summary_file']
        if name not in tables: tables[name]=rows(ROOT/name)
        target=tables[name][int(c['summary_row'])-1]
        col=c['metric'] if name.endswith('recovery_summary.csv') else 'median'
        assert c['value']==target[col] and c['scenario_id']==target['scenario_id'] and c['policy']==target['policy']
        if col=='median': assert c['unit']==target['unit'] and c['spread']==target['spread']
        paths=json.loads(c['source_artifact_paths'])
        assert paths and all((ROOT/p).is_file() for p in paths)
        assert json.loads(c['source_run_ids'])==[Path(p).with_suffix('').relative_to(Path('raw')/c['layer']).as_posix() for p in paths]
        assert (ROOT/c['figure_path']).is_file() and c['verification_status']=='verified_development'
    print('Linked claims',len(ids))


def test_T31_plot_mapping():
    mapping=read(ROOT/'figures/plot_data.json')
    assert len(mapping['figures'])==20
    exports={name:rows(ROOT/'evaluation'/name) for name in ['summary.csv','paired_summary.csv','phase_windows.csv']}
    signatures={name:{tuple(sorted(row.items())) for row in table} for name,table in exports.items()}
    for fig in mapping['figures']:
        assert fig['watermark']=='DEVELOPMENT ONLY' and fig['xlabel'] and fig['ylabel']
        path=ROOT/'figures'/(fig['layer']+'_'+fig['figure'])
        assert path.with_suffix('.png').read_bytes().startswith(b'\x89PNG')
        assert 'DEVELOPMENT ONLY' in path.with_suffix('.svg').read_text(encoding='utf8')
        table={'recovery':'phase_windows.csv','paired_changes':'paired_summary.csv'}.get(fig['figure'],'summary.csv')
        for point in fig['points']:
            assert point['layer']==fig['layer']
            assert point['policy'] in mapping['styles'] and tuple(sorted(point.items())) in signatures[table]


def test_T37_storage():
    count=0
    for manifest in (ROOT/'raw').rglob('storage.json'):
        for name,entry in read(manifest)['files'].items():
            data=(manifest.parent/name).read_bytes()
            assert hashlib.sha256(data).hexdigest()==entry['stored_sha256']
            logical=gzip.decompress(data) if name.endswith('.gz') else data
            assert hashlib.sha256(logical).hexdigest()==entry['logical_sha256']
            assert (len(data),len(logical))==(entry['stored_bytes'],entry['logical_bytes'])
            count+=1
    assert count>40
    print('Verified storage entries',count)
