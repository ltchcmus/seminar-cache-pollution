
"""Regenerate supplementary figures from an existing result bundle."""

import argparse
import json
from pathlib import Path

from .charts import DEFAULT_METRICS, STATISTICS, VIEWS, build
from .evidence import load
from .render import image


def standard(data, identity):
    first = build(data, identity)
    for layer in first['options']['layers']:
        by_layer = build(data, identity, layer=layer)
        for trace in by_layer['options']['traces']:
            common = dict(layer=layer, trace=trace)
            options = build(data, identity, **common)['options']
            for metric in DEFAULT_METRICS[layer]:
                if metric not in options['metrics']:
                    continue
                for view in ('comparison', 'effects', 'distribution'):
                    yield build(data, identity, view=view, metric=metric, **common)
                yield build(data, identity, view='effects', metric=metric, statistic='relative_change_pct', **common)
            for view in ('capacity', 'heatmap', 'recovery', 'tradeoff'):
                yield build(data, identity, view=view, **common)


def export(root, out, selection):
    root, out = root.resolve(), out.resolve()
    if out.is_relative_to(root) or root.is_relative_to(out) or out.exists():
        raise ValueError('Choose a new output directory outside the existing bundle.')
    data, identity = load(root)
    charts = list(standard(data, identity)) if not selection.get('view') else [build(data, identity, **selection)]
    out.mkdir(parents=True, exist_ok=False)
    mapping = []
    for chart in charts:
        sel = chart['selected']
        stem = f"{sel['layer']}-{sel['trace']}-{sel['view']}-{sel['metric']}"
        if sel['view'] == 'effects':
            stem += f"-{sel['statistic']}"
        if any(not c.isascii() or not (c.isalnum() or c in '-_') for c in stem):
            raise ValueError('Unsafe figure identity.')
        files = [f'{stem}.png', f'{stem}.svg']
        for name, fmt in zip(files, ('png', 'svg')):
            (out / name).write_bytes(image(chart, fmt))
        mapping.append(dict(files=files, **{key: value for key, value in chart.items() if key not in ('options', 'identity')}))
    (out / 'mapping.json').write_text(json.dumps(dict(bundle=identity, charts=mapping), indent=2, ensure_ascii=False) + '\n',
                                      encoding='utf-8')
    return len(mapping)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--view', choices=VIEWS)
    parser.add_argument('--statistic', choices=STATISTICS)
    for key in ('layer', 'trace', 'metric', 'capacity', 'scan', 'policy', 'repeat'):
        parser.add_argument(f'--{key}')
    args = vars(parser.parse_args())
    root, out = args.pop('bundle'), args.pop('output')
    selection = {key: value for key, value in args.items() if value is not None}
    if selection and 'view' not in selection:
        parser.error('--view is required when selecting filters')
    try:
        count = export(root, out, selection)
    except (ValueError, OSError) as exc:
        parser.exit(1, f'{exc}\n')
    print(f'Exported {count} chart(s) to {out}')


if __name__ == '__main__':
    main()
