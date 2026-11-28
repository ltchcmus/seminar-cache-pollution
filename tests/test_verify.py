import gzip
import hashlib
import json
from pathlib import Path
import shutil
import pytest
from measure.reader import canonical, digest, lines, read
from measure.verify import inspect, run
from tests.evaluation_support import development_root


@pytest.fixture(scope='module')
def real_root(tmp_path_factory): return development_root(tmp_path_factory.mktemp('evaluation-source')/'root')


def save(path,value): path.write_bytes(canonical(value))


def reseal(root, summary):
    """Test attacker updates checksums: raw semantic checks must still reject."""
    bundle=summary.with_suffix(''); envelope=read(bundle/'storage.json')
    for name,e in envelope['files'].items():
        p=bundle/name; raw=p.read_bytes(); logical=gzip.decompress(raw) if name.endswith('.gz') else raw
        e.update(stored_bytes=len(raw),stored_sha256=hashlib.sha256(raw).hexdigest(),logical_bytes=len(logical),logical_sha256=hashlib.sha256(logical).hexdigest())
    save(bundle/'storage.json',envelope)
    for p in (root/'manifests').glob('run_*.json'):
        v=read(p)
        if v['summary']==summary.relative_to(root).as_posix():
            v['summary_sha256']=digest(summary);v['storage_sha256']=digest(bundle/'storage.json');save(p,v)


@pytest.mark.parametrize('attack',['missing','duplicate','policy','repeat','budget','checksum','request','summary','phase_count','machine','source','config','official','truncated','schema','counters','peak','null_reason','timing','windows','metrics','retries','database','commit','purpose','base','rate_summary'])
def test_negative_real_evidence(real_root,tmp_path,attack):
    root=tmp_path/'attack';shutil.copytree(real_root,root)
    summary=next((root/'raw/db').rglob('run_1.json'));v=read(summary);bundle=summary.with_suffix('')
    if attack=='missing': summary.unlink()
    elif attack=='duplicate': shutil.copyfile(summary,summary.with_name('run_2.json'))
    elif attack in ('policy','repeat','budget','checksum','schema','config'):
        key,value={'policy':('policy','lfu_all'),'repeat':('repeat',2),'budget':('budget_bytes',1),'checksum':('workload_sha256','0'*64),'schema':('schema_version',1),'config':('config_sha256','0'*64)}[attack];v[key]=value;save(summary,v);reseal(root,summary)
    elif attack in ('summary','phase_count','counters','peak','null_reason','timing'):
        p=v['phase_summaries']['pre']
        if attack=='summary':p['hits']+=1
        if attack=='phase_count':p['request_count']-=1
        if attack=='counters':p['admissions']+=1
        if attack=='peak':p['peak_logical_bytes']=v['budget_bytes']+1
        if attack=='null_reason':p['unavailable_reasons']={}
        if attack=='timing':p['duration_s']+=1
        save(summary,v);reseal(root,summary)
    elif attack in ('machine','source','commit','purpose','base'):
        if attack=='machine':v['system_measurements']['machine']['ram_bytes']+=1
        elif attack=='source':v['system_measurements']['source_sha256']['src/cachepol/policies.py']='0'*64
        elif attack=='commit':v['commit']='0'*40
        elif attack=='purpose':v['system_measurements']['purpose']='pilot'
        else:v['system_measurements']['input_provenance']['base_slice_sha256']='0'*64
        save(summary,v);reseal(root,summary)
    elif attack=='official':
        p=root/'manifests/experiment.json';m=read(p);m['purpose']='official';save(p,m)
    elif attack=='truncated':
        p=bundle/'requests.jsonl.gz';p.write_bytes(p.read_bytes()[:-20])
    elif attack=='request':
        p=bundle/'requests.jsonl.gz';q=list(lines(p));q[2000]['hit']=not q[2000]['hit'];p.write_bytes(gzip.compress(b''.join(canonical(x) for x in q),mtime=0));reseal(root,summary)
    elif attack in ('windows','metrics','retries','database','rate_summary'):
        name={'windows':'windows.json','metrics':'metrics.json','retries':'lifecycle.json','database':'lifecycle.json','rate_summary':'metrics.json'}[attack];p=bundle/name;m=read(p)
        if attack=='windows':m['windows'][0]['hits']+=1
        if attack=='metrics':m['totals']['measured']['hits']+=1
        if attack=='rate_summary':m['totals']['measured']['hit_rate_pct']+=1
        if attack=='retries':m['http_configuration']['retries']=1
        if attack=='database':m['prewarm']['cache_state']='changed'
        save(p,m);reseal(root,summary)
    with pytest.raises(Exception) as caught: inspect(root,profile='development')
    save(tmp_path/'rejection.json',dict(attack=attack,rejected=True,error_type=type(caught.value).__name__,reason=str(caught.value)[:1000]))


def test_development_cannot_pass_default_core(real_root):
    with pytest.raises(ValueError,match='contamination'):run(real_root)


def test_streaming_plain_compressed_and_malformed(tmp_path):
    content=b'{"seq":0}\n{"seq":1}\n'
    p=tmp_path/'plain.jsonl';p.write_bytes(content);q=tmp_path/'compressed.jsonl.gz';q.write_bytes(gzip.compress(content))
    assert list(lines(p))==list(lines(q))==[{'seq':0},{'seq':1}]
    for bad in (b'{"x":1,"x":2}\n',b'{"x":NaN}\n',b'{}',b'\n',b'broken\n'):
        p.write_bytes(bad)
        with pytest.raises(ValueError):list(lines(p))


def test_tampered_derived_table_rejected(real_root,tmp_path):
    from measure.aggregate import run as aggregate
    root=tmp_path/'derived';shutil.copytree(real_root,root);aggregate(root)
    p=root/'evaluation/summary.csv';p.write_bytes(p.read_bytes().replace(b'0.3581',b'0.9581'))
    # Always change an actual CSV byte, independently of measured values.
    p.write_bytes(p.read_bytes()+b'fake\n')
    with pytest.raises(ValueError,match='tampered derived'):run(root,profile='development',scope='tables')


def test_independent_core_coverage_enumeration():
    from measure.reader import REPO
    from measure.verify import expected
    config=read(REPO/'measure/scenarios.json')
    descriptors={d['scenario_id']:d for d in read(REPO/'data/scenarios.json')['descriptors']}
    identities=expected('core',descriptors,config)
    assert len(identities)==380
    assert sum(i[0]=='sim' for i in identities)==360
    assert sum(i[0]=='db' for i in identities)==20
    assert {i[3] for i in identities}=={1,2,3,4,5}
    assert len(expected('paired-sim-development',descriptors,config))==20
    assert len(expected('db-parity-development',descriptors,config))==4
