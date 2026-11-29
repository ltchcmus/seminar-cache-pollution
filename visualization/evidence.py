
import csv
import hashlib
import io
import json
from pathlib import Path

from measure import aggregate, verify


FILES = ('summary', 'paired_summary', 'per_run_metrics', 'phase_windows', 'recovery')
LEGACY_LINEAGE = {
    'summary': {'raw_paths'},
    'paired_summary': {'raw_paths'},
}


def read_bytes(root, name):
    file = (root / name).resolve()
    if not file.is_relative_to(root):
        raise ValueError(f'Artifact escapes bundle: {name}')
    return file.read_bytes()


def read_json(root, name):
    return json.loads(read_bytes(root, name))


def csv_rows(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8'), newline='')))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def compare_legacy(name, actual, expected):
    omitted = LEGACY_LINEAGE.get(name, set())

    def projection(rows):
        return [{k: v for k, v in row.items() if k not in omitted} for row in rows]

    if projection(actual) != projection(expected):
        raise ValueError(f'Legacy table differs from raw recomputation: {name}')
    # Use freshly reconstructed lineage with the independently checked numerical rows.
    return expected


def load(root, *, full=True):
    root = Path(root).resolve()
    receipt_path = 'manifests/evaluation.json'
    receipt = read_json(root, receipt_path) if (root / receipt_path).is_file() else {}
    recorded = read_json(root, 'verification.json')
    profile = verify.inferred_profile(root)
    modern = type(receipt.get('evaluation_version')) is int and receipt['evaluation_version'] == 2
    if (root / 'manifests/evaluation.pending.json').exists():
        raise ValueError('Evaluation transaction is incomplete.')
    if modern and full:
        scope = 'official' if profile == 'core' else 'completed'
        report = verify.run(root, profile=profile, scope=scope)
        verification = f'{scope} recomputed'
    elif modern:
        report = recorded
        verification = 'completed receipt inventory checked'
    else:
        if (profile != 'development' or 'evaluation_version' in receipt or
                recorded.get('verification_scope') in ('completed', 'official')):
            raise ValueError('This bundle requires a current completed receipt.')
        records, report = verify.inspect(root, profile=profile)
        rebuilt = aggregate.tables(records, report)
        verification = 'legacy numerical tables recomputed from raw evidence'

    paths = [f'evaluation/{key}.csv' for key in FILES]
    paths.append('verification.json')
    if modern:
        paths.append('manifests/experiment.json')
    snapshot = {name: read_bytes(root, name) for name in paths}
    if modern:
        for name in paths:
            data = snapshot[name]
            item = receipt.get('artifacts', {}).get(name, {})
            if item.get('sha256') != digest(data) or item.get('bytes') != len(data):
                raise ValueError(f'Evaluation receipt inventory mismatch: {name}')
        expected_status = 'verified_official_core' if profile == 'core' else 'verified_development'
        if (receipt.get('status') != 'evaluated' or report.get('status') != expected_status or
                report.get('purpose') != receipt.get('purpose')):
            raise ValueError('Invalid completed evaluation identity.')
        if profile == 'core' and (report.get('official_core_pass') is not True or
                                  receipt.get('official_core_pass') is not True or
                                  report.get('verified_runs') != report.get('expected_runs')):
            raise ValueError('Official core has not passed verification.')
    data = {}
    for key in FILES:
        name = f'evaluation/{key}.csv'
        data[key] = csv_rows(snapshot[name])
        if not modern:
            data[key] = compare_legacy(key, data[key], csv_rows(aggregate.csv_bytes(rebuilt[f'{key}.csv'])))
    experiment = 'manifests/experiment.json' if (root / 'manifests/experiment.json').is_file() else 'manifests/collection.json'
    manifest = read_json(root, experiment)
    identity = {
        'verification': verification,
        'purpose': report['purpose'],
        'profile': profile,
        'verified_runs': report['verified_runs'],
        'source': manifest.get('environment', {}).get('commit'),
        'source_sha256': manifest.get('source_sha256', manifest.get('environment', {}).get('source_sha256')),
        'machine': manifest.get('machine_session_id'),
        'bundle': root.name,
        'inputs': {name: digest(blob) for name, blob in snapshot.items()},
        'receipt_sha256': digest(read_bytes(root, receipt_path)) if receipt else None,
    }
    return data, identity
