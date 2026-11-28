import math
import pytest
from measure.statistics import describe, difference, nearest_rank, number, quantile, ratio
from measure.recovery import recover, summarize


@pytest.mark.parametrize('values,median,q1,q3', [([1,3,9],3,2,6),([1,2,7,10],4.5,1.75,7.75),([5]*5,5,5,5),([7],7,7,7),([None,2,None],2,2,2)])
def test_distribution_oracles(values,median,q1,q3):
    d=describe(values)
    assert (d['median'],d['q1'],d['q3'],d['iqr']) == (median,q1,q3,q3-q1)
    assert d['n'] == len([x for x in values if x is not None])
    assert d['spread'] == max(x for x in values if x is not None)-min(x for x in values if x is not None)


@pytest.mark.parametrize('p,expected',[(.5,5),(.95,10),(.99,10)])
def test_nearest_rank(p,expected): assert nearest_rank(range(1,11),p)==expected


@pytest.mark.parametrize('v',[-1,float('nan'),float('inf'),True,'3'])
def test_invalid_unsigned(v):
    with pytest.raises(ValueError): number(v)


def test_empty_single_identical_and_conversion():
    assert describe([None,None])['median'] is None
    assert describe([3]*5)['spread']==0
    assert nearest_rank([],.95) is None
    assert ratio(3,4,1000)==750
    assert ratio(1,0) is None
    assert describe([-3,1],signed=True)['median']==-1


def test_paired_differences_are_not_difference_of_medians():
    a,b=[1,10,100],[2,30,110]
    assert describe([difference(x,y)['delta'] for x,y in zip(a,b)])['median']==10
    assert quantile(b,.5)-quantile(a,.5)==20
    d=difference(.2,.3,rate=True)
    assert d['percentage_points']==pytest.approx(10)
    assert d['relative_change_pct']==pytest.approx(50)
    assert d['reduction_pct']==pytest.approx(-50)
    assert difference(0,1)['relative_change_pct'] is None
    assert difference(None,1)['delta'] is None


@pytest.mark.parametrize('rates,end', [([1]*30,3000),([0,1,1,1]+[0]*26,4000),([1,1,0,1,1,1]+[0]*24,6000),([0]*27+[1]*3,30000),([0]*30,None)])
def test_recovery_oracles(rates,end):
    r=recover(rates,[1]*30,window_size=1000)
    assert r['recovery_requests']==end
    assert r['recovery_censored'] == (end is None)
    assert r['censor_limit']==30000


def test_zero_control_missing_and_mismatch():
    r=recover([0]*30,[0]*30,window_size=200)
    assert r['recovery_requests']==600 and r['zero_control_windows']==list(range(30))
    assert r['post_window_hit_rate_gaps_pp']==[0]*30
    assert recover([1]*30,None,window_size=200)['status']=='unavailable'
    with pytest.raises(ValueError,match='mismatched'): recover([1]*30,[1]*30,window_size=200,identity='a',control_identity='b')


def test_censor_summary_never_imputes_limit():
    r=recover([1]*30,[1]*30,window_size=200)
    c=recover([0]*30,[1]*30,window_size=200)
    u=recover([0]*30,None,window_size=200)
    s=summarize([r,c,u]);assert s['recovery_rate']==.5 and s['conditional_recovered']['median']==600
    assert (s['recovered_runs'],s['censored_runs'],s['unavailable_runs'])==(1,1,1)
    assert summarize([c,c])['conditional_recovered']['median'] is None


def test_export_unit_conversions():
    from measure.aggregate import unit
    assert unit('wall_start_ns')=='ns'
    assert unit('duration_s')=='s'
    assert unit('cpu_s')=='s'
    assert unit('latency_p95_ms')=='ms'
    assert unit('resident_bytes')=='bytes'
    assert unit('throughput_rps')=='successful requests/s'
