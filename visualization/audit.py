
"""Check existing figure mappings and generate contact sheets for visual inspection."""

import argparse
from collections import Counter
import json
from pathlib import Path

from PIL import Image, ImageDraw

from .evidence import csv_rows, digest, read_bytes, read_json


MATCHES = {
    'hit_rate': ('summary', ('hit_rate',)),
    'modeled_reads': ('summary', ('modeled_backend_reads_per_1000',)),
    'actual_selects': ('summary', ('db_select_attempts_per_1000',)),
    'capacity': ('summary', ('hit_rate',)),
    'hot_retention': ('summary', ('hot_retention_pre', 'hot_retention_scan', 'hot_retention_post')),
    'recovery': ('phase_windows', ()),
    'http_latency': ('summary', ('latency_p50_ms', 'latency_p95_ms', 'latency_p99_ms')),
    'logical_memory': ('summary', ('resident_bytes', 'ghost_bytes', 'peak_logical_bytes')),
    'paired_changes': ('paired_summary', ('hit_rate',)),
    'tradeoffs': ('summary', ()),
}


def row_keys(rows):
    return Counter(tuple(sorted(row.items())) for row in rows)


def expected(figure, layer, inputs):
    table, metrics = MATCHES[figure]
    rows = [row for row in inputs[table] if row['layer'] == layer]
    if figure == 'tradeoffs':
        backend = {'sim': 'modeled_backend_reads_per_1000', 'db': 'db_select_attempts_per_1000'}[layer]
        conditions = {}
        for row in rows:
            if row['metric'] in ('hot_retention_scan', backend) and row['median']:
                conditions.setdefault((row['scenario_id'], row['policy']), []).append(row)
        return [row for pair in conditions.values() if len(pair) == 2 for row in pair]
    if figure == 'paired_changes':
        rows = [row for row in rows if row['statistic'] == 'percentage_points']
    return [row for row in rows if not metrics or row['metric'] in metrics]


def audit(root, output):
    root = root.resolve()
    inputs = {name: csv_rows(read_bytes(root, f'evaluation/{name}.csv'))
              for name in ('summary', 'paired_summary', 'phase_windows')}
    mapping = read_json(root, 'figures/plot_data.json')['figures']
    identities = {(entry['layer'], entry['figure']) for entry in mapping}
    layers = {row['layer'] for row in inputs['summary']}
    if len(identities) != len(mapping) or identities != {(layer, figure) for layer in layers for figure in MATCHES}:
        raise ValueError(f'Incomplete or duplicate original figure mapping in {root.name}.')

    findings = []
    for layer in sorted(layers):
        sheet = Image.new('RGB', (1400, 420 * 5), 'white')
        draw = ImageDraw.Draw(sheet)
        figures = sorted((entry for entry in mapping if entry['layer'] == layer), key=lambda e: e['figure'])
        for i, entry in enumerate(figures):
            key = entry['figure']
            stem = f'{layer}_{key}'
            points = entry['points']
            if row_keys(points) != row_keys(expected(key, layer, inputs)):
                raise ValueError(f'Original figure input differs from sources: {root.name}/{stem}')
            png = root / 'figures' / f'{stem}.png'
            with Image.open(png) as original:
                original.load()
                if original.format != 'PNG':
                    raise ValueError(f'Invalid PNG: {png}')
                original.thumbnail((680, 380), Image.Resampling.LANCZOS)
                x, y = 700 * (i % 2), 420 * (i // 2)
                sheet.paste(original, (x + 10, y + 30))
                draw.text((x + 10, y + 8), stem, fill='#203535')
            names = [f'figures/{stem}.{suffix}' for suffix in ('png', 'svg')]
            findings.append(dict(layer=layer, figure=key, points=len(points),
                                 valid=sum(p.get('median', p.get('hit_rate', '')) != '' for p in points),
                                 source=f'evaluation/{MATCHES[key][0]}.csv',
                                 sha256={name: digest(read_bytes(root, name)) for name in names}))
        sheet.save(output / f'{root.name}-{layer}.png')
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if any(out.is_relative_to(root.resolve()) or root.resolve().is_relative_to(out) for root in args.bundle):
        parser.error('Choose an audit directory outside the bundles')
    out.mkdir(parents=True, exist_ok=False)
    report = {root.name: audit(root, out) for root in args.bundle}
    (out / 'original-plots.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    for name, charts in report.items():
        print(f'{name}: {len(charts)} figures, {sum(row["points"] for row in charts)} mapped rows checked')


if __name__ == '__main__':
    main()
