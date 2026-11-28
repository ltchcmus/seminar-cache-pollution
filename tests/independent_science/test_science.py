# Adapted from Thinh (oppaii230205) independent RC1 review; original retained under reviews/thinh.
"""Run with python -m pytest from the detached release root."""
from itertools import product
from pathlib import Path
import hashlib
import json
import random
import pytest
from cachepol.policies import create_policy
from cachepol.trace import Source, parse_prefix, TraceFormatError
from measure import statistics as actual, recovery
from measure.planning import expand
from tests.independent_science.reference import Reference

POLICIES = ['lru_all', 'lru_twohit', 'lfu_all']


@pytest.mark.parametrize('policy', POLICIES)
@pytest.mark.parametrize('trace,budget,measured_start,expected', [
    ('aabbxyabab',2500,2,[(6,5),(6,4),(5,4)]),
    ('aabbaabb',2200,0,[(2,2),(8,8),(2,2)]),
])
def test_T13_fixtures(trace,budget,measured_start,expected,policy):
    ref = Reference(policy,budget)
    impl = create_policy(policy,budget)
    misses = []
    for key in trace:
        hit = impl.lookup(key).hit
        assert hit == ref.request(key,1024)
        if not hit: impl.complete_miss(key,bytes(1024))
        misses.append(int(not hit))
    assert (sum(misses),sum(misses[measured_start:])) == expected[POLICIES.index(policy)]


@pytest.mark.parametrize('policy', POLICIES)
@pytest.mark.parametrize('budget',[100,330,800,2400])
def test_T14_seeded_state(policy,budget):
    rand = random.Random(20261127)
    impl, ref = create_policy(policy,budget), Reference(policy,budget)
    keys = ['a','é','一','🚲','aa','etc','long'*18]
    for _ in range(500):
        key = rand.choice(keys)
        size = rand.choice([10,50,400,1200])
        observed = impl.lookup(key)
        assert observed.hit == ref.request(key,size)
        if not observed.hit: impl.complete_miss(key,bytes(size))
        state = impl.snapshot()
        assert state['resident_keys'] == sorted(ref.resident)
        assert state['ghost_keys'] == sorted(ref.ghost)
        assert (state['resident_bytes'],state['ghost_bytes']) == (ref.used,ref.markers)
        assert (state['evictions'],state['ghost_evictions']) == (ref.evictions,ref.ghost_evictions)


@pytest.mark.parametrize('values', [[],[None],[4],[9,1],[2,2,8],[9,1,2,100],[2,None,9,None,17]])
def test_T21_distribution(values):
    x = sorted(v for v in values if v is not None)
    got = actual.describe(values)
    assert (got['n_total'],got['n'],got['n_missing']) == (len(values),len(x),len(values)-len(x))
    def q(num):
        if not x: return None
        i, rem = divmod((len(x)-1)*num,4)
        return (x[i]*(4-rem)+x[min(i+1,len(x)-1)]*rem)/4
    assert [got[name] for name in ('minimum','q1','median','q3','maximum')] == [q(i) for i in range(5)]
    assert got['iqr'] == (q(3)-q(1) if x else None)
    for rank in [50,95,99]:
        assert actual.nearest_rank(x,rank/100) == (x[(rank*len(x)+99)//100-1] if x else None)


def test_T22_within_run_p95():
    groups = [[1]*299+[1000],[10,20],[4]*8]
    percentiles = [actual.nearest_rank(g,.95) for g in groups]
    assert percentiles == [1,20,4]
    assert actual.describe(percentiles)['median'] == 4
    assert actual.nearest_rank(sum(groups,[]),.95) == 1
    assert actual.describe([7]*5)['spread'] == 0


@pytest.mark.parametrize('a,b,expected',[(0,1,(1,100,None,None)),(.5,.25,(-.25,-25,-50,50)),(.25,.5,(.25,25,100,-100)),(.5,.5,(0,0,0,0))])
def test_T23_signs(a,b,expected):
    d = actual.difference(a,b,rate=True)
    assert tuple(d[k] for k in ('delta','percentage_points','relative_change_pct','reduction_pct')) == expected


@pytest.mark.parametrize('bits,offset',[('111',3),('110111',6),('0'*27+'111',30),('110'*10,None)])
@pytest.mark.parametrize('width',[200,1000])
def test_T24_matched_windows(bits,offset,width):
    values = [.95 if c=='1' else .945 for c in bits.ljust(30,'0')]
    row = recovery.recover(values,[1]*30,window_size=width)
    assert row['recovery_requests'] == (offset*width if offset else None)
    assert row['recovery_censored'] == (offset is None)
    assert row['censor_limit'] == 30*width


def test_T25_zero_missing_and_censored():
    def run(w,c): return recovery.recover(w,c,window_size=200)
    zero, missing, censored = run([0]*30,[0]*30),run([1]*30,None),run([0]*30,[1]*30)
    assert zero['recovery_requests']==600 and zero['zero_control_windows']==list(range(30))
    assert missing['status']=='unavailable' and missing['recovery_censored'] is None
    with pytest.raises(ValueError): recovery.recover([0]*30,[0]*30,window_size=200,identity='a',control_identity='b')
    result = recovery.summarize([zero,missing,censored])
    assert (result['recovery_rate'],result['conditional_recovered']['median']) == (.5,600)
    assert recovery.summarize([censored])['conditional_recovered']['median'] is None


@pytest.mark.parametrize('invalid',[False,True])
def test_T05_trace_boundaries(tmp_path,invalid):
    raw=b'2,k,1,0,0,get,0\n1,z,1,5,0,set,0\n1,k,1,7,0,GETS,0\n0,k'
    if invalid: raw=b'invalid\n'+raw
    fixture=tmp_path/'prefix'
    fixture.write_bytes(raw)
    source=Source('test','local',hashlib.sha256(raw).hexdigest(),len(raw))
    if invalid:
        with pytest.raises(TraceFormatError,match='row 1'): parse_prefix(fixture,source)
        return
    parsed=parse_prefix(fixture,source)
    assert [r.key for r in parsed.reads]==['real:test:k']*2
    assert parsed.canonical_sizes=={'real:test:k':7}
    assert parsed.statistics['timestamp_inversions']==1 and parsed.statistics['truncated_final_row']


def test_T27_plan():
    cfg=json.loads(Path('measure/scenarios.json').read_text())
    descriptors=json.loads(Path('data/scenarios.json').read_text())['descriptors']
    plan=expand(cfg,descriptors)
    assert plan==expand(cfg,descriptors)
    expected=set()
    for layer,traces,capacities,scans,policies in [('db',['cluster052'],[5],[0,25],POLICIES[:2]),('sim',['cluster052','cluster017'],[1,5,10],[0,10,25,50],POLICIES)]:
        for trace,cap,scan,policy,repeat in product(traces,capacities,scans,policies,range(1,6)):
            expected.add(f'{trace}-{layer}-c{cap:02}-s{scan:02}/{policy}/run_{repeat}')
    assert {r['run_id'] for r in plan['runs']}==expected
    assert len(plan['runs'])==380 and plan['total_requests']==21840000
