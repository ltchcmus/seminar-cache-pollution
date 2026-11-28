from pathlib import Path
import csv
import json
import shutil
import subprocess
import sys

import pytest
from cachepol.policies import create_policy
from measure.aggregate import tables
from reference import Reference


def access(policy,key,size=10):
    hit=policy.lookup(key).hit
    if not hit: policy.complete_miss(key,bytes(size))
    return hit


def test_T10_multiple_victims_and_touch():
    p=create_policy('lru_all',240)
    for k in 'abca': access(p,k)
    access(p,'d',90)
    assert p.snapshot()['resident_keys']==['a','d']
    assert p.snapshot()['evictions']==2 and p.snapshot()['evicted_bytes']==150
    access(p,'x',400)
    assert p.snapshot()['resident_keys']==['a','d']


def test_T11_marker_removal_and_error():
    p=create_policy('lru_twohit',400)
    assert not p.lookup('a').hit
    assert p.snapshot()['ghost_keys']==[]
    assert not access(p,'b') and not access(p,'a')
    assert p.snapshot()['ghost_evictions']==1 and p.snapshot()['evictions']==0
    assert not access(p,'a') and access(p,'a')
    assert p.snapshot()['ghost_keys']==[]
    access(p,'x',400)
    assert p.snapshot()['ghost_keys']==[]


def test_T12_duplicate_touch_and_frequency_reset():
    p=create_policy('lfu_all',150)
    for k in 'ab': access(p,k)
    assert p.complete_miss('a',bytes(10)).admitted
    access(p,'c')
    assert p.snapshot()['resident_keys']==['a','c']
    access(p,'d')
    assert p.snapshot()['resident_keys']==['c','d']
    access(p,'a')
    assert p.snapshot()['resident_keys']==['a','d']
    assert p.snapshot()['duplicate_completions']==1


def test_T23_median_of_matched_differences():
    # Hand-set unit inputs to the table adapter. Values have no benchmark meaning.
    records=[]
    sid='cluster052-sim-c05-s25'
    for policy,counts in [('lru_all',[0,50,51]),('lru_twohit',[100,51,0])]:
        for repeat,count in enumerate(counts,1):
            run=dict(layer='sim',policy=policy,scenario_id=sid,repeat=repeat,budget_bytes=1466625,
                     scenario=dict(trace_id='cluster052',capacity_fraction=.05,scan_fraction=.25,recovery_window=1000),
                     recovery=None,phase_summaries={},system_measurements={'input_provenance':{'base_slice_sha256':'fixture'}})
            records.append(dict(run=run,windows=[0]*30,metrics={'hits':count},path=f'raw/sim/{sid}/{policy}/run_{repeat}.json'))
    output=tables(records,{'purpose':'development','limitations':[],'status':'fixture'})
    delta=next(r for r in output['paired_summary.csv'] if r['metric']=='hits' and r['statistic']=='delta')
    # Paired differences 100, 1, -51 have median 1; change the middle value
    # of the baseline to exercise a case distinct from marginal medians below.
    assert delta['median']==1
    records[1]['metrics']['hits']=5
    output=tables(records,{'purpose':'development','limitations':[],'status':'fixture'})
    delta=next(r for r in output['paired_summary.csv'] if r['metric']=='hits' and r['statistic']=='delta')
    assert delta['median']==46
    # Reordering the comparator values leaves both marginal medians identical.
    records[3]['metrics']['hits'], records[4]['metrics']['hits']=51,100
    output=tables(records,{'purpose':'development','limitations':[],'status':'fixture'})
    delta=next(r for r in output['paired_summary.csv'] if r['metric']=='hits' and r['statistic']=='delta')
    assert delta['median']==51


@pytest.mark.parametrize('variant',['truncated_requests','missing_run','summary_cell'])
def test_T28_T29_archive_damage(tmp_path,variant):
    bundle=tmp_path/'review'
    shutil.copytree('results/development/s6-db-parity',bundle)
    if variant=='truncated_requests':
        f=next(bundle.rglob('requests.jsonl.gz'))
        with f.open('r+b') as stream: stream.truncate(f.stat().st_size-15)
    elif variant=='missing_run':
        next((bundle/'raw').rglob('run_1.json')).unlink()
    else:
        with (bundle/'summary.csv').open('ab') as stream: stream.write(b'broken\n')
    proc=subprocess.run([sys.executable,'-m','measure','verify','--results',str(bundle),'--profile','development'],capture_output=True,text=True)
    print(variant,'exit',proc.returncode,(proc.stderr+proc.stdout)[-500:])
    assert proc.returncode == 1
    from measure.verify import run
    reasons = {'truncated_requests':'checksum', 'missing_run':'missing', 'summary_cell':'tampered frozen export'}
    with pytest.raises(ValueError, match=reasons[variant]) as exc:
        run(bundle, profile='development')
    print(variant, str(exc.value))


def test_T32_predeclared_counterexample():
    sequence='aabbaabb'
    counts=[]
    for budget in (2200,2500):
        pair=[]
        for policy in ('lru_all','lru_twohit'):
            impl=create_policy(policy,budget)
            hot=Reference(policy,budget)
            observed=[access(impl,k,1024) for k in sequence]
            assert observed==[hot.request(k,1024) for k in sequence]
            pair.append(observed.count(False))
        counts.append(pair)
    assert counts==[[2,8],[2,4]]
