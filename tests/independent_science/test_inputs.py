# Adapted from Thinh (oppaii230205) independent RC1 review; original retained under reviews/thinh.
"""Reconstruct the bytes from the publisher prefixes without importing cachepol."""
from collections import Counter
import csv
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import random
import pytest

DATA=Path('data')
MANIFEST=json.loads((DATA/'manifest.json').read_bytes())
DESCRIPTORS=json.loads((DATA/'scenarios.json').read_bytes())['descriptors']
PIN='1c503676d6972d4394a360e09162149a6c00f516'
HASHES={'cluster052':'52428dc51aa1666949266b81dc2cab9504c3eeb68475b7e661ca735fa3a35392',
        'cluster017':'5f7ee16e16c74330c243accd3a5d249b48376f1b0b767cd54c904a86c279d495'}
def sha(data): return hashlib.sha256(data).hexdigest()


@lru_cache
def prefix(trace):
    data=(DATA/'raw'/f'{trace}.prefix').read_bytes()
    complete=data[:data.rfind(b'\n')+1].decode('utf8')
    times=[]; keys=[]; sizes={}; ops=Counter()
    for ts,key,_,size,_,op,_ in csv.reader(io.StringIO(complete)):
        ops[op]+=1
        if op in ('get','gets'):
            qualified=f'real:{trace}:{key}'
            times.append(Decimal(ts)); keys.append(qualified)
            if int(size)>0: sizes.setdefault(qualified,int(size))
    return times,keys,sizes,ops


@pytest.mark.parametrize('trace',HASHES)
def test_T02_provenance(trace):
    raw=(DATA/'raw'/f'{trace}.prefix').read_bytes()
    assert len(raw)==8388608 and sha(raw)==HASHES[trace]
    d=MANIFEST['datasets'][trace]
    assert d['source_url']==f'https://raw.githubusercontent.com/twitter/cache-trace/{PIN}/samples/2020Mar/{trace}'
    license=(DATA/'raw/twitter-license.prefix').read_bytes()
    assert b'Attribution 4.0 International' in license
    assert sha(license)=='9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411'


@pytest.mark.parametrize('trace',HASHES)
def test_T03_source_statistics(trace):
    times,keys,_,ops=prefix(trace)
    observed=MANIFEST['datasets'][trace]['statistics']
    freq=Counter(keys)
    assert observed['operations']==dict(ops)
    assert observed['eligible_read_requests']==len(keys)
    assert observed['unique_keys']==len(freq)
    assert observed['singleton_keys']==sum(n==1 for n in freq.values())
    assert observed['timestamp_inversions']==sum(y<x for x,y in zip(times,times[1:]))


@pytest.mark.parametrize('name',sorted(MANIFEST['bases']))
def test_T04_normalized(name):
    trace,n=name.split('-'); times,keys,sizes,_=prefix(trace)
    output=io.StringIO(newline='')
    writer=csv.writer(output,lineterminator='\n')
    writer.writerow(['seq','ts_s','key','size_bytes'])
    for i in range(int(n)):
        writer.writerow([i,format(times[i].normalize(),'f'),keys[i],sizes.get(keys[i],1024)])
    assert output.getvalue().encode()==(DATA/'normalized'/f'{name}.csv').read_bytes()


@pytest.mark.parametrize('path',sorted(MANIFEST['workloads']))
def test_T07_replacement_bytes(path):
    spec=MANIFEST['workloads'][path]; trace,layer=spec['trace_id'],spec['layer']
    _,keys,_,_=prefix(trace)
    length=10000 if layer=='sim' else 2000
    perm=list(range(length)); random.Random(20261127).shuffle(perm)
    chosen=set(perm[:round(length*spec['scan_fraction'])])
    out=io.StringIO(newline='')
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(['seq','phase','key','size_bytes','is_scan','source_seq'])
    for i in range(length*6):
        p=['warmup','pre','scan','post'][min(3,i//length)]
        offset=i-2*length
        replace=offset in chosen
        k=f'scan:{trace}-{layer}:20261127:{offset}' if replace else keys[i]
        writer.writerow([i,p,k,1024,int(replace),'' if replace else i])
    data=out.getvalue().encode()
    assert (DATA/path).read_bytes()==data
    assert all(d['workload_sha256']==sha(data) for d in DESCRIPTORS if d['workload_path']==path)


@pytest.mark.parametrize('base',sorted(MANIFEST['bases']))
def test_T08_budget_and_controls(base):
    trace,count=base.split('-'); layer='db' if count=='12000' else 'sim'
    keys=set(prefix(trace)[1][:int(count)])
    costs=[1088+len(k.encode()) for k in keys]
    required=16*max(costs)
    minimum=next(n for n in range(required,2*required) if n-n//10>=required)
    for d in DESCRIPTORS:
        if (d['trace_id'],d['layer'])!=(trace,layer): continue
        nominal=int(Fraction(str(d['capacity_fraction']))*sum(costs))
        b=max(minimum,nominal)
        assert (d['budget_bytes'],d['nominal_budget_bytes'],d['minimum_budget_bytes'])==(b,nominal,minimum)
        assert (d['ghost_reserve_bytes'],d['resident_budget_twohit_bytes'])==(b//10,b-b//10)
        assert MANIFEST['scenario_metadata'][d['scenario_id']]['matched_control_id']==d['scenario_id'][:-2]+'00'


def test_T09_sharing():
    assert len(DESCRIPTORS)==26 and len({d['workload_path'] for d in DESCRIPTORS})==10
    for name in MANIFEST['workloads']:
        refs=[d for d in DESCRIPTORS if d['workload_path']==name]
        assert refs and len({d['workload_sha256'] for d in refs})==1
        assert all(d['repeats']==5 and d['concurrency']==1 and d['offered_rps'] is None for d in refs)
