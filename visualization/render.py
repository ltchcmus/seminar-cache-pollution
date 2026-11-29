
from io import BytesIO
from threading import Lock
import textwrap

from matplotlib import colormaps
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator, PercentFormatter
import numpy as np

from .charts import POLICIES


COLORS = {'lru_all': '#305668', 'lru_twohit': '#a2512e', 'lfu_all': '#714873'}
PAPER, INK = '#ffffff', '#233637'
RENDER_LOCK = Lock()


def label(metric):
    return {
        'db_select_attempts_per_1000': 'Actual PostgreSQL SELECT attempts per 1,000 requests',
        'modeled_backend_reads_per_1000': 'Modeled backend reads per 1,000 requests',
        'hot_retention_scan': 'Hot-set retention at scan boundary',
        'latency_p95_ms': 'Per-run p95 HTTP latency',
    }.get(metric, metric.replace('_', ' '))


def fraction(text):
    return f'{float(text):.0%}'


def grouped(ax, chart):
    effects = chart['view'] == 'effects'
    points = chart['points']
    scans = chart['options']['scans']
    policies = [p for p in chart['options']['policies'] if not effects or p != 'lru_all']
    positions = {scan: i for i, scan in enumerate(scans)}
    span = .74 / max(len(policies), 1)
    for i, policy in enumerate(policies):
        available = [p for p in points if p['policy'] == policy and p['median'] is not None]
        if not available:
            continue
        xs = [positions[p['scan']] + span * (i - (len(policies) - 1) / 2) for p in available]
        display = POLICIES[policy] + (' vs LRU' if effects else '')
        ax.bar(xs, [p['median'] for p in available], width=span * .91, color=COLORS[policy], label=display)
        for x, p in zip(xs, available):
            spread(ax, x, p, INK)
            if p['median'] == 0:
                ax.plot(x, 0, marker='o', color=COLORS[policy], zorder=3)
    ax.axhline(0, color=INK, linewidth=.8)
    ax.set_xticks(range(len(scans)), [fraction(scan) for scan in scans])
    ax.set_xlabel('Scan replacement fraction')
    ax.set_ylabel('percent' if chart['unit'] == 'fraction' and not effects else chart['unit'])


def spread(ax, x, point, color):
    if point['n'] >= 2:
        med = point['median']
        ax.errorbar(x, med, yerr=[[med - point['q1']], [point['q3'] - med]], color=color,
                    linestyle='none', capsize=3, linewidth=1.1, zorder=4)


def capacity(ax, chart):
    caps = chart['options']['capacities']
    points = {(p['policy'], p['capacity']): p for p in chart['points']}
    for policy in chart['options']['policies']:
        series = [points.get((policy, cap)) for cap in caps]
        ys = [p['median'] if p else None for p in series]
        if all(y is None for y in ys):
            continue
        xs = [float(cap) for cap in caps]
        ax.plot(xs, ys, marker='o', color=COLORS[policy], label=POLICIES[policy])
        for x, p in zip(xs, series):
            if p and p['median'] is not None:
                spread(ax, x, p, INK)
    ax.set_xticks([float(cap) for cap in caps], [fraction(cap) for cap in caps])
    ax.set_xlabel('Cache capacity fraction')
    ax.set_ylabel(chart['unit'])


def heatmap(ax, chart):
    caps, scans = chart['options']['capacities'], chart['options']['scans']
    points = {(p['capacity'], p['scan']): p for p in chart['points']}
    values = np.full((len(caps), len(scans)), np.nan)
    for i, cap in enumerate(caps):
        for j, scan in enumerate(scans):
            p = points.get((cap, scan))
            if p and p['median'] is not None:
                values[i, j] = p['median']
    cmap = colormaps['viridis'].with_extremes(bad='#eeeeec')
    image = ax.imshow(values, aspect='auto', origin='lower', cmap=cmap)
    if np.isfinite(values).any():
        bar = ax.figure.colorbar(image, ax=ax, fraction=.045, label=chart['unit'])
        if chart['unit'] == 'fraction':
            bar.ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    for i, cap in enumerate(caps):
        for j, scan in enumerate(scans):
            p = points.get((cap, scan))
            value = values[i, j]
            if np.isfinite(value):
                color = INK if image.norm(value) > .65 else '#ffffff'
                text = f'{value:.2%}' if chart['unit'] == 'fraction' else f'{value:.4g}'
                ax.text(j, i, f"{text}\nn={p['n']}", ha='center', va='center', color=color, fontsize=8)
            else:
                ax.text(j, i, '—', ha='center', va='center', color=INK, fontsize=9)
    ax.set_xticks(range(len(scans)), [fraction(s) for s in scans])
    ax.set_yticks(range(len(caps)), [fraction(c) for c in caps])
    ax.set_xlabel('Scan replacement fraction')
    ax.set_ylabel('Cache capacity fraction')


def distribution(ax, chart):
    points = chart['points']
    for i, p in enumerate(points):
        color = COLORS[p['policy']]
        if p['n'] >= 2:
            spec = dict(med=p['median'], q1=p['q1'], q3=p['q3'], whislo=p['minimum'],
                        whishi=p['maximum'], fliers=[])
            ax.bxp([spec], positions=[i], widths=.45, manage_ticks=False,
                   boxprops=dict(color=color), medianprops=dict(color=color, linewidth=2))
        valid = [r['value'] for r in p['repeats'] if r['value'] is not None]
        if valid:
            offsets = np.linspace(-.13, .13, len(valid)) if len(valid) > 1 else [0]
            ax.scatter(i + np.array(offsets), valid, color=color, zorder=4)
    ax.set_xticks(range(len(points)), [f"{POLICIES[p['policy']]}\nn={p['n']}/{p['n_total']}" for p in points])
    if points:
        ax.set_xlim(-.6, len(points) - .4)
    ax.set_ylabel(chart['unit'])


def recovery(ax, chart):
    ends = [p['end'] for p in chart['points']]
    for item, line, style, color in (
        ('hit_rate', 'Observed', '-', '#305668'), ('control', 'Matched control', '--', '#714873'),
        ('threshold', 'Recovery threshold', ':', '#a2512e'),
    ):
        values = [p[item] for p in chart['points']]
        if any(y is not None for y in values):
            ax.plot(ends, values, label=line, linestyle=style, color=color, linewidth=1.8)
    obs = chart.get('observation', {})
    if obs.get('status') == 'recovered' and obs['end'] is not None:
        ax.axvline(obs['end'], color=INK, linewidth=1, label='Recovery observed')
    if obs.get('status') == 'censored' and obs['limit'] is not None:
        ax.axvline(obs['limit'], color=INK, linestyle='-.', linewidth=1, label='Censoring limit')
    ax.set_xlabel('Post-phase requests (window end)')
    ax.set_ylabel('Hit rate')
    ax.set_ylim(0, 1.02)


def tradeoff(ax, chart):
    for point in chart['points']:
        x, y = point['retention'], point['backend']
        if x and y and x['median'] is not None and y['median'] is not None:
            policy = point['policy']
            ax.scatter(x['median'], y['median'], color=COLORS[policy], label=POLICIES[policy], s=68)
    ax.set_xlabel('Hot-set retention at scan boundary')
    ax.set_ylabel('Modeled reads / 1,000 requests' if chart['selected']['layer'] == 'sim'
                  else 'Actual SELECT attempts / 1,000 requests')
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1))
    ax.set_xlim(0, 1)


DRAW = {
    'comparison': grouped, 'effects': grouped, 'capacity': capacity, 'heatmap': heatmap,
    'distribution': distribution, 'recovery': recovery, 'tradeoff': tradeoff,
}


def canvas(chart):
    fig = Figure(figsize=(9.8, 5.4), facecolor=PAPER, layout='constrained')
    ax = fig.subplots()
    ax.spines[['top', 'right']].set_visible(False)
    ax.set_axisbelow(True)
    if chart['kind'] != 'heatmap':
        ax.grid(axis='y', alpha=.19)
    s = chart['selected']
    conditions = [s['layer'].upper(), s['trace']]
    if chart['view'] not in ('recovery', 'tradeoff'):
        conditions.append(label(s['metric']))
    if chart['kind'] in ('comparison', 'effects', 'distribution', 'recovery', 'tradeoff'):
        conditions.append(f"{fraction(s['capacity'])} capacity")
    if chart['kind'] in ('capacity', 'distribution', 'recovery', 'tradeoff'):
        conditions.append(f"{fraction(s['scan'])} scan")
    if chart['kind'] in ('heatmap', 'recovery'):
        conditions.append(POLICIES[s['policy']])
    if 'repeat' in s:
        conditions.append(f"repeat {s['repeat']}")
    fig.suptitle(chart['title'], color=INK, weight='bold', fontsize=18)
    ax.set_title('  ·  '.join(conditions), fontsize=10, color=INK, pad=14)
    DRAW[chart['kind']](ax, chart)
    if chart['kind'] != 'heatmap' and chart['unit'] == 'fraction' and chart['view'] != 'effects':
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    if chart['kind'] != 'heatmap':
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6))
    handles, labels = ax.get_legend_handles_labels()
    if handles:
        ax.legend(handles, labels, loc='best', frameon=True, facecolor=PAPER, fontsize=8)
    if chart['view'] == 'tradeoff':
        available = bool(handles)
    else:
        available = any(p.get('n', 1) > 0 for p in chart['points'])
    if not available:
        ax.text(.5, .52, 'No valid observations for this selection', transform=ax.transAxes,
                ha='center', va='center', color=INK, bbox=dict(facecolor=PAPER, edgecolor='none'))
    samples = {(p['n'], p['n_total']) for p in chart['points'] if 'n' in p and p['n']}
    count = ', '.join(f'{n}/{total}' for n, total in sorted(samples))
    subtitle = f'  |  valid/total repeats: {count}' if count else ''
    footer = (f"{chart['identity']['purpose'].upper()}  |  {chart['identity']['bundle']}{subtitle}\n"
              f"{chart['explanation']}")
    words = footer.split('\n')
    ax.annotate('\n'.join(textwrap.fill(line, 125) for line in words), xy=(0, 0), xycoords='axes fraction',
                xytext=(0, -61 if chart['kind'] == 'distribution' else -50), textcoords='offset points',
                annotation_clip=False, va='top', fontsize=8, color=INK)
    return fig


def image(chart, format, *, preview=False):
    if format not in ('png', 'svg'):
        raise ValueError('Choose PNG or SVG.')
    buffer = BytesIO()
    with RENDER_LOCK:
        canvas(chart).savefig(buffer, format=format, dpi=140 if preview else 300)
    return buffer.getvalue()
