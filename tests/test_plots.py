import csv
from measure import aggregate,plots
from measure.reader import read
from tests.evaluation_support import development_root


def test_real_headless_plots_and_mapping(tmp_path):
    root=development_root(tmp_path/'space with Unicode Đ')
    aggregate.run(root);files=plots.run(root)
    assert len(files)==40
    for p in files:
        if p.suffix=='.png':assert p.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
        else:assert '<svg' in p.read_text() and 'DEVELOPMENT ONLY' in p.read_text()
    m=read(root/'figures/plot_data.json')
    assert len(m['figures'])==20 and set(m['styles'])=={'lru_all','lru_twohit','lfu_all'}
    assert all(f['watermark']=='DEVELOPMENT ONLY' and f['xlabel'] and f['ylabel'] for f in m['figures'])
    latency=next(f for f in m['figures'] if f['layer']=='db' and f['figure']=='http_latency')
    assert {p['metric'] for p in latency['points']}=={'latency_p50_ms','latency_p95_ms','latency_p99_ms'}
    assert 'ms' in latency['ylabel'] and latency['spread'].startswith('minimum')
    modeled=next(f for f in m['figures'] if f['layer']=='db' and f['figure']=='modeled_reads')
    assert all(not p['median'] for p in modeled['points'])


def test_multiple_capacity_facets_are_distinct_test_only(tmp_path,monkeypatch):
    # Explicit rendering fixture, not verified research evidence.
    from measure import verify
    from measure.aggregate import csv_bytes
    root=development_root(tmp_path/'mapping-fixture');aggregate.run(root)
    path=root/'evaluation/summary.csv'
    with path.open(encoding='utf-8') as stream:data=list(csv.DictReader(stream))
    extra=[]
    for row in data:
        item=dict(row);item['capacity_fraction']='0.01';item['scenario_id']='TEST_ONLY_'+item['scenario_id'];extra.append(item)
    path.write_bytes(csv_bytes(data+extra))
    monkeypatch.setattr(verify,'run',lambda *a,**k:None)
    monkeypatch.setattr(plots,'SPECS',plots.SPECS[:1])
    plots.run(root)
    mapping=read(root/'figures/plot_data.json')
    assert all(len(f['facets'])==2 for f in mapping['figures'])
    assert all(any(p['scenario_id'].startswith('TEST_ONLY_') for p in f['points']) for f in mapping['figures'])
