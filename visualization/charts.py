
import json
from collections import defaultdict


POLICIES = {'lru_all': 'LRU', 'lru_twohit': 'Two-hit', 'lfu_all': 'LFU'}
VIEWS = {
    'comparison': 'Policy comparison',
    'capacity': 'Capacity sensitivity',
    'heatmap': 'Capacity and scan',
    'effects': 'Paired policy effects',
    'distribution': 'Repeat distribution',
    'recovery': 'Matched-control recovery',
    'tradeoff': 'Hot retention and backend reads',
}
STATISTICS = {
    'delta': 'Absolute difference (policy − LRU)',
    'relative_change_pct': 'Relative difference versus LRU',
    'percentage_points': 'Percentage point difference (policy − LRU)',
    'reduction_pct': 'Relative reduction versus LRU',
}
DEFAULT_METRICS = {
    'sim': ('hit_rate', 'modeled_backend_reads_per_1000', 'hot_retention_scan', 'peak_logical_bytes'),
    'db': ('hit_rate', 'db_select_attempts_per_1000', 'latency_p95_ms', 'hot_retention_scan', 'peak_logical_bytes'),
}


def number(value):
    return float(value) if value not in ('', None) else None


def reference(table, index, row):
    paths = json.loads(row['raw_paths']) if 'raw_paths' in row else [
        row.get('raw_path'), row.get('control_path'),
    ]
    return {'table': f'evaluation/{table}.csv', 'data_row': index, 'raw_paths': list(dict.fromkeys(p for p in paths if p))}


def entries(data, table, **filters):
    return [(row, reference(table, i, row)) for i, row in enumerate(data[table], 1)
            if all(row.get(key) == value for key, value in filters.items())]


def unique(rows, field, *, fractions=False):
    return sorted({r[field] for r, _ in rows}, key=float if fractions else None)


def describe(row, ref):
    return {
        'policy': row['policy'], 'capacity': row['capacity_fraction'], 'scan': row['scan_fraction'],
        'scenario': row['scenario_id'], 'n': int(row['n']), 'n_total': int(row['n_total']),
        'unit': row['unit'],
        **{key: number(row[key]) for key in ('median', 'minimum', 'maximum', 'q1', 'q3', 'iqr')},
        'sources': [ref],
    }


def build(data, identity, *, view='comparison', layer='', trace='', metric='', capacity='', scan='', policy='', statistic='delta', repeat=''):
    if view not in VIEWS or statistic not in STATISTICS:
        raise ValueError('Choose a supported chart and paired statistic.')
    all_rows = entries(data, 'summary')
    layers = unique(all_rows, 'layer')
    layer = choose(layer, layers, 'layer')
    rows = entries(data, 'summary', layer=layer)
    traces = unique(rows, 'trace_id')
    trace = choose(trace, traces, 'trace')
    rows = entries(data, 'summary', layer=layer, trace_id=trace)
    metrics = sorted({r['metric'] for r, _ in rows if int(r['n']) > 0 or r['metric'] == 'recovery_requests'})
    metric = choose(metric or ('hit_rate' if 'hit_rate' in metrics else ''), metrics, 'metric')
    conditions = entries(data, 'summary', layer=layer, trace_id=trace, metric=metric)
    capacities = unique(conditions, 'capacity_fraction', fractions=True)
    scans = unique(conditions, 'scan_fraction', fractions=True)
    policies = unique(conditions, 'policy')
    capacity = choose(capacity, capacities, 'capacity')
    scan = choose(scan, scans, 'scan', last=view in ('distribution', 'recovery', 'tradeoff'))
    policy = choose(policy or ('lru_all' if 'lru_all' in policies else ''), policies, 'policy')
    options = dict(layers=layers, traces=traces, metrics=metrics, capacities=capacities, scans=scans,
                   policies=policies, statistics=STATISTICS, views=VIEWS)
    selected = dict(view=view, layer=layer, trace=trace, metric=metric, capacity=capacity, scan=scan,
                    policy=policy, statistic=statistic)
    chart = dict(view=view, kind=view, title=VIEWS[view], options=options, selected=selected,
                 identity=identity, unit=conditions[0][0]['unit'], points=[])
    fixed = dict(layer=layer, trace_id=trace, metric=metric)
    if view in ('comparison', 'capacity', 'heatmap'):
        if view == 'capacity' and len(capacities) < 2:
            chart['kind'] = 'comparison'
            chart['title'] = 'Policies at the available capacity'
        row_filter = {
            'comparison': ('capacity_fraction', capacity),
            'capacity': ('scan_fraction', scan),
            'heatmap': ('policy', policy),
        }[chart['kind']]
        chart['points'] = [describe(r, ref) for r, ref in conditions if r[row_filter[0]] == row_filter[1]]
        chart['explanation'] = ('Medians across available repeats. Whiskers span Q1–Q3 when n ≥ 2. '
                                'A missing condition has no plotted value.')
        if view == 'capacity' and chart['kind'] == 'comparison':
            chart['explanation'] = 'Only one capacity is available, so this view compares policies across scan fractions. ' + chart['explanation']
        if view == 'heatmap':
            chart['explanation'] = 'Cells show the median and valid repeat count. Blank cells are unavailable.'
    elif view == 'effects':
        pairs = entries(data, 'paired_summary', **fixed, capacity_fraction=capacity, statistic=statistic)
        points = [describe(r, ref) for r, ref in pairs]
        summaries = {(row['policy'], row['scan_fraction']): describe(row, ref) for row, ref in conditions
                     if row['capacity_fraction'] == capacity}
        for point in points:
            point['baseline'] = summaries.get(('lru_all', point['scan']))
            point['proposal'] = summaries.get((point['policy'], point['scan']))
        chart.update(points=points, unit=pairs[0][0]['unit'] if pairs else '', title=STATISTICS[statistic],
                     explanation='The median is computed from differences within each repeat. Unpaired or undefined effects are unavailable. The sign indicates direction. Whiskers span Q1–Q3 for n ≥ 2.')
    elif view == 'distribution':
        runs = defaultdict(list)
        for row, ref in entries(data, 'per_run_metrics', **fixed, capacity_fraction=capacity, scan_fraction=scan):
            runs[row['policy']].append(dict(repeat=int(row['repeat']), value=number(row['value']),
                                           reason=row['unavailable_reason'], sources=[ref]))
        chart['points'] = [dict(describe(r, ref), repeats=sorted(runs[r['policy']], key=lambda x: x['repeat']))
                           for r, ref in conditions if r['capacity_fraction'] == capacity and r['scan_fraction'] == scan]
        chart['explanation'] = ('Dots show individual repeats. At n ≥ 2 the box is Q1–Q3 with a median line '
                                'and min–max whiskers. For recovery requests, the distribution includes recovered runs only.')
    elif view == 'recovery':
        recovery(chart, data, repeat)
    else:
        tradeoff(chart, data)
    return chart


def choose(value, options, name, *, last=False):
    if not options or (value and value not in options):
        raise ValueError(f'No matching {name} in the selected bundle or condition.')
    return value or (options[-1] if last else options[0])


def recovery(chart, data, repeat):
    sel = chart['selected']
    fixed = dict(layer=sel['layer'], trace_id=sel['trace'], capacity_fraction=sel['capacity'],
                 scan_fraction=sel['scan'], policy=sel['policy'])
    rows = entries(data, 'recovery', **fixed)
    options = unique(rows, 'repeat', fractions=True)
    chart['options']['repeats'] = options
    chart['explanation'] = ('Each point is a post-phase window. The dashed line is the same-policy, '
                            'same-repeat zero-scan control. The threshold is computed from the control '
                            'and the recorded factor. Censored runs have no observed recovery event.')
    chart['unit'] = 'fraction'
    if not options:
        return
    repeat = choose(repeat, options, 'repeat')
    sel['repeat'] = repeat
    record, ref = next((r, ref) for r, ref in rows if r['repeat'] == repeat)
    chart['observation'] = dict(status=record['status'], end=number(record['recovery_requests']),
                                limit=number(record['censor_limit']), factor=number(record['recovery_threshold']),
                                streak=int(record['recovery_consecutive_windows']), sources=[ref])
    factor = chart['observation']['factor']
    for r, ref in entries(data, 'phase_windows', **fixed, repeat=repeat):
        control = number(r['control_hit_rate'])
        chart['points'].append({
            'end': int(r['end_offset_exclusive']), 'hit_rate': number(r['hit_rate']), 'control': control,
            'threshold': control * factor if control is not None and factor is not None else None,
            'sources': [ref],
        })
    chart['points'].sort(key=lambda x: x['end'])


def tradeoff(chart, data):
    sel = chart['selected']
    backend = 'modeled_backend_reads_per_1000' if sel['layer'] == 'sim' else 'db_select_attempts_per_1000'
    grouped = defaultdict(dict)
    for row, ref in entries(data, 'summary', layer=sel['layer'], trace_id=sel['trace'],
                            capacity_fraction=sel['capacity'], scan_fraction=sel['scan']):
        if row['metric'] in ('hot_retention_scan', backend):
            grouped[row['policy']][row['metric']] = describe(row, ref)
    chart['points'] = [dict(policy=policy, retention=rows.get('hot_retention_scan'), backend=rows.get(backend))
                       for policy, rows in grouped.items()]
    chart['unit'] = backend
    chart['explanation'] = ('Each point is one policy at the selected capacity and scan. Coordinates are separate '
                            'repeat medians; a policy is plotted only where both values are available.')
