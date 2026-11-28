"""Independent coverage, integrity, raw metric and derived table verification."""
import hashlib
import subprocess
from collections import Counter
from pathlib import Path
from measure.reader import REPO, canonical, check_run, digest, read, require, safe, validate


def expected(profile, descriptors, config):
    result = set()
    for d in descriptors.values():
        layer = d['layer']
        if profile == 'sim-only' and layer != 'sim': continue
        if profile == 'development' and (d['trace_id'] != 'cluster052' or d['capacity_fraction'] != .05 or d['scan_fraction'] != .25): continue
        if profile in ('paired-sim-development','db-parity-development') and (d['trace_id'] != 'cluster052' or d['capacity_fraction'] != .05 or d['scan_fraction'] not in (0,.25) or layer != ('sim' if profile == 'paired-sim-development' else 'db')): continue
        if profile == 'pilot-paired' and (d['trace_id'] != 'cluster052' or d['capacity_fraction'] != .05 or d['scan_fraction'] not in (0,.25)): continue
        if profile == 'pilot' and layer == 'sim' and (d['trace_id'] != 'cluster052' or d['capacity_fraction'] != .05 or d['scan_fraction'] != .25): continue
        policies = ['lru_all'] if profile == 'development' else config[layer]['policies']
        if profile in ('paired-sim-development','pilot-paired'): policies = ['lru_all','lru_twohit']
        repeats = range(1,6) if profile in ('core','sim-only','paired-sim-development') else [1]
        result.update((layer,d['scenario_id'],p,r) for p in policies for r in repeats)
    return result


def inspect(results_dir: Path, *, profile='core'):
    require(profile in ('core','sim-only','development'), 'unknown verification profile')
    root = Path(results_dir).resolve()
    require(root.is_dir(), 'missing evidence directory')
    for name,sha in read(REPO/'docs/s01/freeze_manifest.json')['artifacts_sha256'].items():
        if name != 'README.md': require(digest(REPO/name) == sha, 'frozen scientific artifact drift')
    config = read(REPO/'measure/scenarios.json')
    cfg_sha = hashlib.sha256(canonical(config)).hexdigest()
    descriptors = {d['scenario_id']:d for d in read(REPO/'data/scenarios.json')['descriptors']}
    data_manifest = read(REPO/'data/manifest.json')
    conditions = {(l,t,c,s) for l in ('sim','db') for t in config[l]['trace_ids'] for c in config[l].get('capacity_fractions',config['capacity_fractions']) for s in config[l].get('scan_fractions',config['scan_fractions'])}
    require({(d['layer'],d['trace_id'],d['capacity_fraction'],d['scan_fraction']) for d in descriptors.values()} == conditions, 'trusted index coverage drift')
    for d in descriptors.values():
        validate('scenario_descriptor',d)
        require(d['config_sha256'] == cfg_sha and d['repeats'] == 5 and d['policies'] == config[d['layer']]['policies'], 'configuration drift')
    experiment_path = root/'manifests/experiment.json'
    imported = not experiment_path.exists()
    manifest = read(root/'manifests/collection.json') if imported else read(experiment_path)
    require(manifest.get('collection_version' if imported else 'experiment_schema_version') == 1, 'manifest version')
    plan = manifest['plan']
    require(manifest['purpose'] in ('development','pilot','official'), 'invalid purpose')
    require(hashlib.sha256(canonical(plan)).hexdigest() == manifest['plan_sha256'], 'plan checksum')
    declared = plan['profile']
    require(declared in ('core','sim-only','development','pilot','pilot-paired','paired-sim-development','db-parity-development'), 'unknown plan profile')
    if profile != 'development':
        require(not imported and declared == profile and manifest['purpose'] == 'official', 'development/pilot contamination or wrong official scope')
        require(not manifest['environment']['code_worktree_dirty'], 'dirty official candidate')
    else: require(manifest['purpose'] != 'official', 'official evidence requires explicit official verification')
    if manifest['purpose'] == 'official':
        env = manifest['environment']
        for name,sha in dict(env['source_sha256'], **{'requirements.lock':env['dependency_lock_sha256']}).items():
            content = subprocess.check_output(['git','show',f"{env['commit']}:{name}"],cwd=REPO)
            require(hashlib.sha256(content).hexdigest() == sha, 'official source differs from clean candidate commit')
    target = expected(declared, descriptors, config)
    entries = plan['runs']
    require(plan['plan_version'] == 1 and plan['scientific_schema_version'] == 2 and plan['seed'] == config['seed'], 'plan version/seed')
    ids = [(e['layer'],e['scenario_id'],e['policy'],e['repeat']) for e in entries]
    require(len(ids) == len(set(ids)) and set(ids) == target and plan['total_runs'] == len(target), 'missing/duplicate/unexpected planned runs')
    require(plan['config_sha256'] == cfg_sha, 'plan scientific config drift')
    require(plan['counts'] == dict(Counter(e['layer'] for e in entries)) and plan['total_requests'] == sum(e['request_count'] for e in entries), 'plan counts')
    actual_paths = list((root/'raw').rglob('run_*.json'))
    require(len(actual_paths) == len(target), 'missing/duplicate/unexpected raw runs')
    require(not any(root.rglob('*.failed.json')) and not any(root.rglob('*.partial')) and not any(root.rglob('*.lock')), 'failed/incomplete execution')
    by_path = {p.relative_to(root).as_posix():p for p in actual_paths}
    if imported:
        origins = manifest['origins']
        require(len(origins) == len(target) and len({o['copied'] for o in origins}) == len(target), 'import origin coverage')
        require({o['copied'] for o in origins} == set(by_path), 'import origin paths')
        for o in origins: require(digest(safe(root,o['copied'])) == o['sha256'], 'import origin checksum')
    records = []
    for order,e in enumerate(entries):
        d = descriptors.get(e['scenario_id']); require(d is not None,'unexpected scenario')
        rid = f"{d['scenario_id']}/{e['policy']}/run_{e['repeat']}"
        require(e['run_id'] == rid and e['order'] == order and e['budget_bytes'] == d['budget_bytes'] and e['workload_sha256'] == d['workload_sha256'], 'plan entry identity')
        require(e['request_count'] == sum(d['phase_lengths'].values()), 'planned request count')
        name = f"raw/{e['layer']}/{rid}.json"
        require(name in by_path, 'missing run')
        if not imported:
            receipt = read(root/f'manifests/run_{order:03d}.json')
            require(receipt['status'] == 'ok' and receipt['run_id'] == rid and receipt['order'] == order and receipt['summary'] == name, 'run receipt identity')
            require(receipt['summary_sha256'] == digest(by_path[name]) and receipt['storage_sha256'] == digest(by_path[name].with_suffix('')/'storage.json'), 'run receipt checksum')
        record = check_run(root,by_path[name],d)
        r = record['run']; m = r['system_measurements']
        require(m.get('run_id') == rid, 'system run identity')
        require((r['layer'],r['scenario_id'],r['policy'],r['repeat']) == ids[order], 'wrong run policy/repeat')
        require(m.get('purpose') == manifest['purpose'], 'mixed purposes')
        require(m.get('evidence_class') == ('OFFICIAL' if manifest['purpose'] == 'official' else 'DEVELOPMENT_ONLY'), 'evidence class contamination')
        require(r['commit'] == manifest['environment']['commit'], 'mixed source commits')
        if not imported:
            require(m.get('machine_session_id') == manifest['machine_session_id'] and m.get('experiment_plan_sha256') == manifest['plan_sha256'] and m.get('run_order') == order, 'machine/session/plan identity')
        env = manifest['environment']
        for k,v in m['source_sha256'].items():
            name = k if '/' in k else 'src/cachepol/'+k
            require(env['source_sha256'].get(name) == v, 'mixed source instrumentation')
        if r['layer'] == 'db':
            for k in ('machine','platform','python','dependencies','dependency_lock_sha256'):
                require(m[k] == env[k], f'incompatible environment {k}')
        else:
            require(m['hardware']['logical_cpus'] == env['machine']['logical_cpus'] and m['hardware']['total_ram_bytes'] == env['machine']['ram_bytes'] and m['hardware']['platform'] == env['platform'] and m['software_versions']['python'] == env['python'], 'incompatible SIM machine')
        require(r['concurrency'] == 1 and r['offered_rps'] is None, 'unfair concurrency')
        require(m['input_provenance']['status'] == 'linked_S2_manifest_and_index', 'unlinked workload provenance')
        provenance = m['input_provenance']; source = data_manifest['datasets'][d['trace_id']]
        base = data_manifest['bases'][data_manifest['scenario_metadata'][d['scenario_id']]['base_id']]
        for key,value in dict(manifest_sha256=digest(REPO/'data/manifest.json'),descriptor_index_sha256=digest(REPO/'data/scenarios.json'),base_slice_sha256=base['sha256'],raw_prefix_sha256=source['sha256_source_or_prefix'],source_commit=source['source_commit_or_version'],source_url=source['source_url']).items():
            require(provenance[key] == value, 'input source/base provenance drift')
        records.append(record)
    if not imported:
        done = read(root/'manifests/execution.json')
        require(done['status'] == 'ok' and done['planned_runs'] == done['executed_runs'] == len(target), 'incomplete execution marker')
        require(len(list((root/'manifests').glob('run_*.json'))) == len(target), 'receipt coverage')
    db = [x for x in records if x['lifecycle']]
    if db:
        require(all(x['lifecycle']['prewarm'] == db[0]['lifecycle']['prewarm'] and x['lifecycle']['http_configuration'] == db[0]['lifecycle']['http_configuration'] for x in db), 'database/prewarm/instrumentation drift')
    from measure.recovery import recover
    controls = {(x['run']['scenario_id'],x['run']['policy'],x['run']['repeat']):x for x in records}
    for x in records:
        r = x['run']; control_id = data_manifest['scenario_metadata'][r['scenario_id']]['matched_control_id']
        control = controls.get((control_id,r['policy'],r['repeat']))
        if r['recovery'] is not None:
            result = recover(x['windows'],control['windows'] if control else None,window_size=r['scenario']['recovery_window'])
            for key in ('recovery_requests','recovery_censored','zero_control_windows','post_window_hit_rate_gaps_pp'):
                require(r['recovery'][key] == result[key], 'tampered matched-control recovery')
    report = dict(verification_version=1,status='verified_development' if profile == 'development' else 'verified_official_'+profile,
                  official_core_pass=profile == 'core',profile=profile,declared_profile=declared,purpose=manifest['purpose'],
                  expected_runs=len(target),verified_runs=len(records),config_sha256=cfg_sha,
                  raw=[dict(path=r['path'],sha256=r['raw_sha256'],integrity=r['integrity_level']) for r in records],
                  limitations=sorted({r['limitation'] for r in records}) + (['Imported historical collection: machine identity is a producer hardware description, not cryptographically attested. No new execution or official plan is inferred.'] if imported else []))
    return records,report


def inferred_profile(root):
    p = Path(root)/'manifests/experiment.json'
    m = read(p if p.exists() else Path(root)/'manifests/collection.json')
    return m['plan']['profile'] if m['purpose'] == 'official' else 'development'


def scoped_report(report, scope):
    result = dict(report, verification_scope=scope)
    if scope not in ('completed', 'official'):
        result.update(status='verified_' + scope, official_core_pass=False)
    return result


def check_tables(root, report, records, *, required):
    from measure.aggregate import tables, csv_bytes, markdown_bytes
    out = root/'evaluation'
    frozen = ('summary.csv', 'phase_windows.csv', 'claims.csv')
    if required or any((root/name).exists() for name in frozen):
        require(out.is_dir(), 'partial derived exports: missing evaluation directory')
    if not out.exists():
        return []
    exported = tables(records, report)
    artifacts = []
    for name, rows in exported.items():
        expected = csv_bytes(rows)
        paths = [out/name]
        if name in frozen:
            paths.append(root/name)
        for path in paths:
            require(path.is_file() and path.read_bytes() == expected, f'tampered derived table {name}: {path.parent.name}')
            artifacts.append(path)
    path = out/'tables.md'
    require(path.is_file() and path.read_bytes() == markdown_bytes(exported, report), 'tampered derived Markdown table')
    return [*artifacts, path]


def completed_receipt(root, report, records, *, evaluator):
    from xml.etree import ElementTree
    from PIL import Image
    from measure.plots import SPECS, STYLES, figure_points, mapping_entry, rows

    require(not (root/'manifests/execution.failed.json').exists(), 'failed execution cannot be a completed evaluation')
    artifacts = check_tables(root, report, records, required=True)
    verification = root/'verification.json'
    scope = 'official' if report['profile'] == 'core' else 'completed'
    require(verification.is_file() and verification.read_bytes() == canonical(scoped_report(report, scope)),
            'missing or stale verification report')
    artifacts.append(verification)
    out = root/'evaluation'
    summary, paired, windows = [rows(out/name) for name in ('summary.csv', 'paired_summary.csv', 'phase_windows.csv')]
    mapping_path = root/'figures/plot_data.json'
    require(mapping_path.is_file(), 'missing plot mapping')
    mapping = read(mapping_path)
    require(set(mapping) == {'styles', 'figures'} and canonical(mapping['styles']) == canonical(STYLES), 'invalid plot styles')
    layers = {record['run']['layer'] for record in records}
    expected = {(layer, spec[0]): spec for layer in layers for spec in SPECS}
    entries = mapping['figures']
    require(isinstance(entries, list) and len(entries) == len(expected), 'incorrect figure mapping count')
    seen = set()
    for actual in entries:
        key = actual['layer'], actual['figure']
        require(key in expected and key not in seen, 'invalid or duplicate figure identity')
        seen.add(key)
        layer, name = key
        spec = expected[key]
        points = figure_points(layer, name, spec[2], summary, paired, windows)
        entry = mapping_entry(layer, spec, summary, [], report['purpose'])
        require(canonical({k: v for k, v in actual.items() if k != 'points'}) ==
                canonical({k: v for k, v in entry.items() if k != 'points'}), 'invalid figure metadata')
        require(isinstance(actual['points'], list) and
                actual['points'] == points, 'plot data differs from verified tables')
    images = []
    for layer, name in sorted(expected):
        png = root/f'figures/{layer}_{name}.png'
        svg = root/f'figures/{layer}_{name}.svg'
        require(png.is_file() and svg.is_file(), 'missing completed figure')
        with Image.open(png) as image:
            require(image.format == 'PNG', 'incorrect figure image format')
            image.verify()
        require(ElementTree.parse(svg).getroot().tag == '{http://www.w3.org/2000/svg}svg', 'incorrect SVG root')
        images.extend((png, svg))
    require({p.name for p in (root/'figures').iterdir()} == {p.name for p in [mapping_path, *images]},
            'unexpected figure inventory')
    identity = [p for p in (root/'manifests/experiment.json', root/'manifests/collection.json',
                            root/'manifests/execution.json') if p.is_file()]
    inventory = {}
    for path in [*identity, *artifacts, mapping_path, *images]:
        relative = path.relative_to(root).as_posix()
        require(path.resolve().is_relative_to(root.resolve()), 'artifact path escapes evidence root')
        inventory[relative] = dict(type=path.suffix.removeprefix('.'), bytes=path.stat().st_size, sha256=digest(path))
    return dict(evaluation_version=2, status='evaluated', scope=report['profile'], figures=len(images),
                official_core_pass=report['official_core_pass'], purpose=report['purpose'],
                raw_sha256=hashlib.sha256(canonical(report['raw'])).hexdigest(),
                evaluator=evaluator, artifacts=inventory)


def evaluate(results_dir: Path, *, profile: str, include_tables: bool = True):
    from cachepol.execution import environment
    from measure import aggregate, plots

    root = Path(results_dir)
    records, report = inspect(root, profile=profile)
    pending = root/'manifests/evaluation.pending.json'
    # Exclusive marker prevents concurrent regeneration. A failed attempt remains
    # inspectable as raw evidence, and must be regenerated into a separate root.
    with pending.open('xb') as stream:
        stream.write(canonical({'status': 'evaluation_pending'}))
    if include_tables:
        aggregate.run(root, audit=(records, report))
    plots.run(root, audit=(records, report))
    source = environment()
    evaluator = {k: source[k] for k in ('commit', 'source_sha256', 'code_worktree_dirty')}
    check_evaluator(evaluator)
    scope = 'official' if profile == 'core' else 'completed'
    require(profile != 'core' or not evaluator['code_worktree_dirty'], 'official evaluation requires clean source')
    aggregate.publish(root/'verification.json', canonical(scoped_report(report, scope)))
    receipt = completed_receipt(root, report, records, evaluator=evaluator)
    aggregate.publish(root/'manifests/evaluation.json', canonical(receipt))
    pending.unlink()
    return receipt


def check_evaluator(evaluator):
    require(isinstance(evaluator, dict) and set(evaluator) == {'commit', 'source_sha256', 'code_worktree_dirty'},
            'invalid evaluator identity')
    def hex_digest(value, length):
        return isinstance(value, str) and len(value) == length and all(c in '0123456789abcdef' for c in value)
    require(hex_digest(evaluator['commit'], 40) and type(evaluator['code_worktree_dirty']) is bool,
            'invalid evaluator commit or tree status')
    hashes = evaluator['source_sha256']
    require(isinstance(hashes, dict) and bool(hashes) and all(
        name.startswith(('measure/', 'src/', 'scripts/')) and path_is_relative(name) and hex_digest(value, 64)
        for name, value in hashes.items()), 'invalid evaluator source digest')


def path_is_relative(name):
    path = Path(name)
    return not path.is_absolute() and not path.drive and '..' not in path.parts and '\\' not in name


def run(results_dir: Path, *, profile: str = 'core', scope: str = 'completed'):
    """Audit an explicitly selected scope. Library callers may check table exports alone."""
    require(scope in ('raw', 'tables', 'completed', 'official'), 'unknown verification scope')
    require(scope != 'official' or profile == 'core', 'official publication requires core profile')
    root = Path(results_dir)
    records, report = inspect(root, profile=profile)
    if scope in ('completed', 'official'):
        require(not (root/'manifests/evaluation.pending.json').exists(), 'evaluation transaction incomplete')
        receipt_path = root/'manifests/evaluation.json'
        require(receipt_path.is_file(), 'missing evaluation receipt')
        receipt = read(receipt_path)
        require(type(receipt.get('evaluation_version')) is int and receipt['evaluation_version'] == 2,
                'legacy or unsupported evaluation receipt')
        evaluator = receipt.get('evaluator')
        check_evaluator(evaluator)
        if profile == 'core':
            from cachepol.execution import environment
            require(not evaluator['code_worktree_dirty'] and evaluator['source_sha256'] == environment()['source_sha256'],
                    'official evaluator source mismatch')
        expected = completed_receipt(root, report, records, evaluator=evaluator)
        require(canonical(receipt) == canonical(expected), 'evaluation receipt identity or checksum mismatch')
    elif scope == 'tables':
        check_tables(root, report, records, required=True)
    result = scoped_report(report, 'official' if scope == 'completed' and profile == 'core' else scope)
    return result
