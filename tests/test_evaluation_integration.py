import csv
import gzip
from pathlib import Path
import pytest
from measure import aggregate, verify
from measure.reader import read
from tests.evaluation_support import development_root


def test_real_s5_end_to_end(tmp_path):
    root=development_root(tmp_path/'real')
    output=aggregate.run(root);verify.run(root,profile='development',scope='tables')
    report=read(root/'verification.json')
    assert report['verified_runs']==2 and report['official_core_pass'] is False
    with (output/'per_run_metrics.csv').open() as f:rows=list(csv.DictReader(f))
    summary=next((root/'raw/db').rglob('run_1.json'));r=read(summary)
    # Separate independent arithmetic over original successful request logs.
    with gzip.open(root/r['request_log'],'rt') as f:requests=[__import__('json').loads(line) for line in f]
    measured=[q for q in requests if q['phase']!='warmup'];assert len(measured)==10000
    latency=sorted(q['latency_ms'] for q in measured if q['status']==200)
    def value(metric):return next(v['value'] for v in rows if v['layer']=='db' and v['metric']==metric)
    assert float(value('latency_p95_ms'))==latency[9499]
    assert int(value('db_select_attempts'))==sum(q['db_select_attempted'] for q in measured)
    assert float(value('hit_rate'))==sum(q['hit'] for q in measured)/10000
    with (output/'recovery.csv').open() as f:assert all(r['status']=='unavailable' and not r['recovery_requests'] for r in csv.DictReader(f))
    with (output/'claims.csv').open() as f:
        claims=list(csv.DictReader(f));assert claims and all(v['source_artifact_paths'] and v['known_limitations'].startswith('DEVELOPMENT') for v in claims)
        assert all((root/v['summary_file']).is_file() for v in claims)
        assert any(v['metric']=='unavailable_runs' and v['value']=='1' for v in claims)
        assert all(v['sample_count']=='0' and not v['value'] for v in claims if v['metric']=='conditional_median')


def test_cli_missing_evidence_nonzero(tmp_path,capsys):
    from measure.cli import main
    assert main(['verify','--results',str(tmp_path),'--profile','development'])==1
    assert 'Execution failed' in capsys.readouterr().err
