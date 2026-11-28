"""F1.2 regressions. Claim and plot expectations extend Thinh's RC1 review."""
import json
from pathlib import Path
import shutil

import pytest

from measure import aggregate, plots, verify
from measure.reader import canonical, digest, read


def record(layer, scan, policy, repeat, rate):
    scenario = f'cluster052-{layer}-c05-s{scan:02}'
    return {
        'run': dict(layer=layer, scenario_id=scenario, policy=policy, repeat=repeat,
                    budget_bytes=100000, recovery=None,
                    scenario=dict(trace_id='cluster052', capacity_fraction=.05,
                                  scan_fraction=scan / 100, recovery_window=1000 if layer == 'sim' else 200),
                    system_measurements={'input_provenance': {'base_slice_sha256': 'a' * 64}},
                    phase_summaries={}),
        'path': f'raw/{layer}/{scenario}/{policy}/run_{repeat}.json',
        'windows': [rate] * 30,
        'metrics': dict(hit_rate=rate, hot_retention_scan=rate, modeled_backend_reads_per_1000=100,
                        db_select_attempts_per_1000=100),
    }


def report(layer):
    return dict(status='verified_development', purpose='pilot', profile='development',
                declared_profile='pilot-paired', official_core_pass=False, expected_runs=1,
                verified_runs=1, raw=[dict(path=f'raw/{layer}/sample', sha256='b' * 64)], limitations=[])


def test_recovery_lineage_from_repeats_controls_both_policies_and_censoring():
    records = []
    for policy in ('lru_all', 'lru_twohit'):
        for repeat in range(1, 6):
            # Repeat 3 lacks a matched control. Repeat 2 is censored.
            if repeat != 3:
                records.append(record('db', 0, policy, repeat, .5))
            treatment = .0 if repeat == 2 or policy == 'lru_twohit' else .5
            records.append(record('db', 25, policy, repeat, treatment))
    exports = aggregate.tables(records, report('db'))
    claims = exports['claims.csv']
    for c in claims:
        if c['metric'] == 'recovery_requests' or c['metric'].startswith('recovery_requests:') or c['summary_file'].endswith('recovery_summary.csv'):
            paths = c['source_artifact_paths']
            repeats = range(1, 6) if c['scan_fraction'] else (1, 2, 4, 5)
            policies = ('lru_all', 'lru_twohit') if ':' in c['metric'] else (c['policy'],)
            expected = []
            for repeat in repeats:
                for policy in policies:
                    expected.append(record('db', int(c['scan_fraction']*100), policy, repeat, .5)['path'])
                    if c['scan_fraction'] and repeat != 3:
                        expected.append(record('db', 0, policy, repeat, .5)['path'])
            assert paths == expected
            assert len(paths) == len(set(paths))
            assert c['source_run_ids'] == [x.removeprefix('raw/db/').removesuffix('.json') for x in expected]
    groups = {(r['scan_fraction'], r['policy']):r for r in exports['recovery_summary.csv']}
    lru, two = [groups[.25, policy] for policy in ('lru_all','lru_twohit')]
    assert (lru['conditional_n'], lru['conditional_median'], lru['recovery_rate']) == (3, 600, .75)
    assert (lru['recovered_runs'], lru['censored_runs'], lru['unavailable_runs']) == (3, 1, 1)
    assert (two['conditional_n'], two['conditional_median'], two['recovery_rate']) == (0, None, 0)
    assert two['censored_runs'] == 4


def test_single_repeat_uses_neither_wrong_policy_nor_wrong_repeat_control():
    treatment = record('sim', 25, 'lru_twohit', 1, 1)
    wrong_policy = record('sim', 0, 'lru_all', 1, 1)
    wrong_repeat = record('sim', 0, 'lru_twohit', 2, 1)
    correct = record('sim', 0, 'lru_twohit', 1, 1)
    for control, expected, samples in [(None, [treatment['path']], 0),
                                        (correct, [treatment['path'], correct['path']], 1)]:
        records = [treatment, wrong_policy, wrong_repeat]
        if control:
            records.append(control)
        claims = aggregate.tables(records, report('sim'))['claims.csv']
        c = next(c for c in claims if c['metric'] == 'recovery_requests' and c['scan_fraction'] == .25)
        assert c['source_artifact_paths'] == expected and c['sample_count'] == samples


@pytest.fixture(scope='module', params=['sim', 'db'])
def evaluated(tmp_path_factory, request):
    root = tmp_path_factory.mktemp('evaluation-scope')
    (root/'manifests').mkdir()
    layer = request.param
    audit = [record(layer, 0, 'lru_all', 1, .5)], report(layer)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(verify, 'inspect', lambda *a, **k: audit)
        verify.evaluate(root, profile='development')
    return root, audit


def test_one_layer_completed_raw_and_official_scopes(evaluated, monkeypatch, tmp_path):
    root, audit = evaluated
    monkeypatch.setattr(verify, 'inspect', lambda *a, **k: audit)
    before = {p:p.stat().st_mtime_ns for p in root.rglob('*') if p.is_file()}
    assert verify.run(root, profile='development', scope='completed')['verification_scope'] == 'completed'
    assert verify.run(root, profile='development', scope='completed')['official_core_pass'] is False
    with pytest.raises(ValueError, match='requires core'):
        verify.run(root, profile='development', scope='official')
    assert before == {p:p.stat().st_mtime_ns for p in before}
    copy = tmp_path/'raw'; shutil.copytree(root, copy)
    (copy/'figures/plot_data.json').unlink()
    assert verify.run(copy, profile='development', scope='raw')['status'] == 'verified_raw'


@pytest.mark.parametrize('damage', ['missing_mapping','missing_png','missing_svg','missing_receipt',
    'receipt_status','no_tables','duplicate_mapping','figure','layer','figure_count','points','schema',
    'bad_png','bad_svg','broken_claim','stale','hash','missing_csv','source','pending','unsafe','partial','duplicate_key'])
def test_incomplete_or_corrupt_completed_artifacts(evaluated, damage, monkeypatch, tmp_path):
    source, audit = evaluated
    root = tmp_path/'copy'; shutil.copytree(source, root)
    monkeypatch.setattr(verify, 'inspect', lambda *a, **k: audit)
    mapping = root/'figures/plot_data.json'
    png = next((root/'figures').glob('*.png'))
    svg = next((root/'figures').glob('*.svg'))
    receipt = root/'manifests/evaluation.json'
    table = root/'evaluation/summary.csv'
    files = {'missing_mapping':mapping,'missing_png':png,'missing_svg':svg,'missing_receipt':receipt,'missing_csv':table}
    if damage in files:
        files[damage].unlink()
    elif damage in {'duplicate_mapping','figure','layer','points','schema'}:
        value = read(mapping)
        entry = value['figures'][0]
        if damage == 'duplicate_mapping': value['figures'][1] = entry
        if damage == 'figure': entry['figure'] = 'wrong'
        if damage == 'layer': entry['layer'] = 'wrong'
        if damage == 'points': entry['points'][0]['median'] = '0.9999'
        if damage == 'schema': del entry['xlabel']
        mapping.write_bytes(canonical(value))
        # Even a resealed mapping must match the independently recomputed data.
        value = read(receipt)
        value['artifacts']['figures/plot_data.json'].update(bytes=mapping.stat().st_size, sha256=digest(mapping))
        receipt.write_bytes(canonical(value))
    elif damage == 'no_tables':
        (root/'evaluation').rename(root/'old-evaluation')
        for p in ('claims.csv', 'summary.csv', 'phase_windows.csv'):
            (root/p).unlink()
    elif damage == 'bad_png': png.write_bytes(b'bad PNG')
    elif damage == 'bad_svg': svg.write_bytes(b'<svg broken')
    elif damage == 'broken_claim':
        p = root/'claims.csv'; p.write_bytes(p.read_bytes().replace(b'plot_data.json',b'missing.json'))
    elif damage == 'stale': table.write_bytes(table.read_bytes()+b'stale\n')
    elif damage == 'pending': (root/'manifests/evaluation.pending.json').write_bytes(b'{}')
    else:
        v = read(receipt)
        name = next(iter(v['artifacts']))
        if damage == 'receipt_status': v['status'] = 'partial'
        if damage == 'figure_count': v['figures'] -= 1
        if damage == 'hash': v['artifacts'][name]['sha256'] = '0'*64
        if damage == 'source': v['raw_sha256'] = '0'*64
        if damage == 'unsafe': v['artifacts']['../outside'] = v['artifacts'].pop(name)
        if damage == 'partial': del v['artifacts'][name]
        receipt.write_bytes(canonical(v))
        if damage == 'duplicate_key':
            key = json.dumps(name).encode()+b':'+canonical(v['artifacts'][name]).strip()+b','
            receipt.write_bytes(receipt.read_bytes().replace(b'"artifacts":{', b'"artifacts":{'+key, 1))
    with pytest.raises((ValueError, OSError, SyntaxError, KeyError)):
        verify.run(root, profile='development', scope='completed')


@pytest.mark.parametrize('point', ['tables','claims','plots','receipt','finalization'])
def test_interruption_never_publishes_completed_status(evaluated, point, monkeypatch, tmp_path):
    source, audit = evaluated
    root = tmp_path/'copy'; shutil.copytree(source, root)
    monkeypatch.setattr(verify, 'inspect', lambda *a, **k: audit)
    original_publish = aggregate.publish
    original_unlink = Path.unlink
    def publish(path, data):
        if (point, Path(path).name) in {('claims','claims.csv'), ('receipt','evaluation.json')}:
            raise RuntimeError(point)
        original_publish(path, data)
    def unlink(self, *args, **kwargs):
        if point == 'finalization' and self.name == 'evaluation.pending.json':
            raise RuntimeError(point)
        original_unlink(self, *args, **kwargs)
    def fail(*args, **kwargs):
        raise RuntimeError(point)
    def no_render(*args, **kwargs):
        return []
    monkeypatch.setattr(aggregate, 'publish', publish)
    monkeypatch.setattr(Path, 'unlink', unlink)
    if point == 'tables':
        monkeypatch.setattr(aggregate, 'run', fail)
    monkeypatch.setattr(plots, 'run', fail if point == 'plots' else no_render)
    with pytest.raises(RuntimeError, match=point):
        verify.evaluate(root, profile='development')
    with pytest.raises(ValueError, match='transaction incomplete'):
        verify.run(root, profile='development', scope='completed')
    assert verify.run(root, profile='development', scope='raw')['official_core_pass'] is False
    with pytest.raises(FileExistsError):
        verify.evaluate(root, profile='development')
