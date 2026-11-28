"""Owner-authored five-repeat oracles with rational expected values."""
from fractions import Fraction
from itertools import product
from statistics import median
import pytest
from measure.statistics import describe,nearest_rank,difference
from measure.recovery import recover,summarize
from measure.aggregate import tables
from tests.test_evaluation_completion import record,report


@pytest.mark.parametrize("values",[[1,2,3,4,100],[0]*5,[None,2,8,20,None],[-5,-1,0,3,8]])
def test_five_repeat_quantiles_and_paired_values(values):
    observed=describe(values,signed=True)
    x=sorted(Fraction(v) for v in values if v is not None)
    def quantile(p):
        if not x:return None
        h=(len(x)-1)*p;i=h.numerator//h.denominator
        return x[i]+(x[min(i+1,len(x)-1)]-x[i])*(h-i)
    for key,p in [('q1',Fraction(1,4)),('median',Fraction(1,2)),('q3',Fraction(3,4))]:
        assert observed[key]==float(quantile(p))
    assert observed['iqr']==float(quantile(Fraction(3,4))-quantile(Fraction(1,4)))
    a,b=[1,2,3,100,200],[2,4,13,101,210]
    deltas=[y-x for x,y in zip(a,b)]
    assert describe([difference(x,y)['delta'] for x,y in zip(a,b)])['median']==median(deltas)==2


@pytest.mark.parametrize("endings",[[3,4,6,10,30],[None,3,None,30,4],[None]*5,[3]*5])
def test_five_repeat_recovery_censoring_and_lineage(endings):
    records=[];expected=[]
    for i,end in enumerate(endings,1):
        control=record('db',0,'lru_all',i,1)
        treatment=record('db',25,'lru_all',i,0)
        bits=[0.0]*30
        if end:
            bits[end-3:end]=[.95]*3
        treatment['windows']=bits
        records.extend((control,treatment))
        got=recover(bits,[1.0]*30,window_size=200)
        expected.append(got)
        assert got['recovery_requests']==(end*200 if end else None)
    actual=tables(records,report('db'))
    summary=next(x for x in actual['recovery_summary.csv'] if x['scan_fraction']==.25)
    times=[200*end for end in endings if end]
    assert summary['recovered_runs']==len(times) and summary['censored_runs']==5-len(times)
    assert summary['conditional_median']==(median(times) if times else None)
    for c in actual['claims.csv']:
        if c['scan_fraction']!=.25 or (c['metric']!='recovery_requests' and not c['summary_file'].endswith('recovery_summary.csv')):continue
        assert len(c['source_artifact_paths'])==10
        assert c['source_artifact_paths']==[r['path'] for pair in zip(records[1::2],records[::2]) for r in pair]
        assert c['sample_count']==(len(times) if c['metric'] in ('recovery_requests','conditional_median') else 5)


def test_five_distinct_run_percentiles_do_not_pool_latency():
    groups=[[1]*99+[1000],[2]*100,[5]*100,[9]*100,[10]*100]
    per=[nearest_rank(g,.95) for g in groups]
    expected=[1,2,5,9,10]
    assert per==expected
    assert describe(per)['median']==5 and describe(per)['iqr']==7
    assert describe([7]*5)['spread']==0


@pytest.mark.parametrize("trace,budget",[
    ('aabbxyabab',2500),('aabbaabb',2200),('ababab'+''.join(chr(100+i) for i in range(30))+'ababab',2500),
    ('a'*20,2500),('abcdefghijklmnop',2500),('aabb'+''.join(''.join(chr(100+4*j+i) for i in range(4))+'abab' for j in range(4)),2500)])
def test_predeclared_tradeoff_oracle(trace,budget,record_property):
    from tests.independent_science.reference import Reference
    miss={}
    for p in ('lru_all','lru_twohit','lfu_all'):
        oracle=Reference(p,budget);miss[p]=sum(not oracle.request(k,1024) for k in trace)
    record_property('synthetic_tradeoff',str(dict(trace=trace,budget=budget,misses=miss)))
    if trace=='aabbaabb':assert (miss['lru_all'],miss['lru_twohit'])==(2,8)
    if trace.startswith('ababab'):assert miss['lru_twohit']==miss['lru_all']
    if trace.startswith('aabbdefg'):assert miss['lru_twohit']<miss['lru_all']
