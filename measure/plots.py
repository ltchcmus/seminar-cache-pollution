"""Headless figures and auditable data mapping; no invented missing observations."""
import csv
import json
import math
from statistics import median
from pathlib import Path

from measure.aggregate import publish
from measure.reader import canonical, read

STYLES = {'lru_all':('#0072B2','o','LRU'), 'lru_twohit':('#D55E00','s','Two-hit LRU'), 'lfu_all':('#009E73','^','LFU (supplementary)')}
SPECS = [
    ('hit_rate','Hit rate versus pollution','hit_rate','Scan pollution (%)','Hit rate (fraction)'),
    ('modeled_reads','Modeled backend reads','modeled_backend_reads_per_1000','Scan pollution (%)','Modeled reads / 1000 requests'),
    ('actual_selects','Actual PostgreSQL SELECTs','db_select_attempts_per_1000','Scan pollution (%)','SELECT attempts / 1000 requests'),
    ('capacity','Capacity sensitivity','hit_rate','Capacity (% of base bytes)','Hit rate (fraction)'),
    ('hot_retention','Hot-set retention','hot_retention_scan','Scan pollution (%)','Pre-cached hot keys retained (fraction)'),
    ('recovery','Matched-control recovery curves',None,'Post requests','Window hit rate (fraction)'),
    ('http_latency','HTTP latency','latency_p95_ms','Scan pollution (%)','Per-run latency percentile (ms)'),
    ('logical_memory','Logical memory and ghost overhead','peak_logical_bytes','Scan pollution (%)','Logical bytes'),
    ('paired_changes','Paired changes','hit_rate','Scan pollution (%)','Change − LRU (percentage points)'),
    ('tradeoffs','All conditions: reads versus retained hot keys',None,'Pre-cached hot keys retained (fraction)','Backend reads / 1000 requests'),
]


def rows(path):
    with path.open(encoding='utf-8',newline='') as f: return list(csv.DictReader(f))


def run(results_dir: Path) -> list[Path]:
    import matplotlib
    matplotlib.use('Agg',force=True)
    import matplotlib.pyplot as plt
    from measure.verify import inferred_profile, run as verify
    root = Path(results_dir)
    verify(root,profile=inferred_profile(root))
    report = read(root/'verification.json')
    summary = rows(root/'evaluation/summary.csv')
    paired = rows(root/'evaluation/paired_summary.csv')
    window_rows = rows(root/'evaluation/phase_windows.csv')
    recovery = rows(root/'evaluation/recovery.csv')
    output = root/'figures'; files=[]; mapping=[]
    for layer in sorted({r['layer'] for r in summary}):
        for name,title,metric,xlabel,ylabel in SPECS:
            def facet(row):
                if name == 'capacity': return (row['trace_id'],'scan '+row['scan_fraction'])
                if name in ('recovery','tradeoffs'): return (row['trace_id'],'capacity '+row['capacity_fraction'],'scan '+row['scan_fraction'])
                return (row['trace_id'],'capacity '+row['capacity_fraction'])
            keys=sorted({facet(r) for r in summary if r['layer']==layer})
            cols=min(3,len(keys)); count_rows=math.ceil(len(keys)/cols)
            fig,axes=plt.subplots(count_rows,cols,figsize=(7*cols,4.8*count_rows),layout='constrained',squeeze=False)
            panels=dict(zip(keys,axes.flat))
            for unused in list(axes.flat)[len(keys):]:unused.set_visible(False)
            fig.suptitle(f'{layer.upper()} — {title}')
            for key,ax in panels.items():ax.set(title='; '.join(key),xlabel=xlabel,ylabel=ylabel)
            points=[]
            if name == 'recovery':
                groups={}
                for r in window_rows:
                    if r['layer'] == layer: groups.setdefault((r['scenario_id'],r['policy']),[]).append(r)
                for (scenario,policy), rs in sorted(groups.items()):
                    ax=panels[facet(rs[0])]
                    color,marker,label=STYLES[policy]
                    buckets={i:[r for r in rs if int(r['window_index'])==i] for i in range(30)}
                    x=[int(buckets[i][0]['end_offset_exclusive']) for i in range(30)]
                    y=[median(float(r['hit_rate']) for r in buckets[i]) for i in range(30)]
                    lower=[min(float(r['hit_rate']) for r in buckets[i]) for i in range(30)]
                    upper=[max(float(r['hit_rate']) for r in buckets[i]) for i in range(30)]
                    ax.plot(x,y,color=color,label=f'{label}; n={len({r["repeat"] for r in rs})}')
                    ax.fill_between(x,lower,upper,color=color,alpha=.12)
                    cy=[median(float(r['control_hit_rate']) for r in buckets[i] if r['control_hit_rate']) if any(r['control_hit_rate'] for r in buckets[i]) else float('nan') for i in range(30)]
                    if any(r['control_hit_rate'] for r in rs): ax.plot(x,cy,color=color,linestyle='--',alpha=.6,label=f'{label} matched control')
                    points.extend(rs)
                for key,ax in panels.items():
                    counts={status:sum(r['layer']==layer and facet(r)==key and r['status']==status for r in recovery) for status in ('recovered','censored','unavailable')}
                    ax.text(.01,.02,'; '.join(f'{k}: {v}' for k,v in counts.items()),transform=ax.transAxes,fontsize=7)
            elif name == 'tradeoffs':
                conditions={(r['scenario_id'],r['policy']):{} for r in summary if r['layer']==layer}
                for r in summary:
                    if r['layer']==layer: conditions[(r['scenario_id'],r['policy'])][r['metric']]=r
                for (scenario,policy), ms in sorted(conditions.items()):
                    a,b=ms['hot_retention_scan'],ms['modeled_backend_reads_per_1000' if layer=='sim' else 'db_select_attempts_per_1000']
                    if a['median'] and b['median']:
                        ax=panels[facet(a)]
                        color,marker,label=STYLES[policy];ax.scatter(float(a['median']),float(b['median']),color=color,marker=marker,label=f'{scenario} {label}')
                        points.extend([a,b])
            else:
                metrics = [metric]
                if name == 'http_latency': metrics=['latency_p50_ms','latency_p95_ms','latency_p99_ms']
                if name == 'logical_memory': metrics=['resident_bytes','ghost_bytes','peak_logical_bytes']
                if name == 'hot_retention': metrics=['hot_retention_pre','hot_retention_scan','hot_retention_post']
                selected = [r for r in (paired if name=='paired_changes' else summary) if r['layer']==layer and r['metric'] in metrics and (name!='paired_changes' or r['statistic']=='percentage_points')]
                groups={}
                for r in selected:
                    key=(r['trace_id'],r['scan_fraction'] if name=='capacity' else r['capacity_fraction'],r['policy'],r['metric'])
                    groups.setdefault(key,[]).append(r)
                for (trace,condition,policy,m),rs in sorted(groups.items()):
                    ax=panels[facet(rs[0])]
                    rs.sort(key=lambda r:float(r['capacity_fraction'] if name=='capacity' else r['scan_fraction']))
                    color,marker,label=STYLES[policy]
                    if len(metrics)>1:marker=('o','s','^')[metrics.index(m)]
                    x=[100*float(r['capacity_fraction'] if name=='capacity' else r['scan_fraction']) for r in rs]
                    y=[float(r['median']) if r['median'] else float('nan') for r in rs]
                    lower=[float(r['median'])-float(r['minimum']) if r['median'] else 0 for r in rs]
                    upper=[float(r['maximum'])-float(r['median']) if r['median'] else 0 for r in rs]
                    ax.errorbar(x,y,yerr=[lower,upper],color=color,marker=marker,linestyle='none',capsize=3,label=f'{trace} {condition} {label} {m}; n='+','.join(r['n'] for r in rs))
                    points.extend(rs)
            for key,ax in panels.items():
                panel_points=[p for p in points if facet(p)==key]
                valid = any(p.get('median','') != '' for p in panel_points) if name not in ('recovery','tradeoffs') else bool(panel_points)
                if not valid: ax.text(.5,.5,'Unavailable in this evidence scope',ha='center',transform=ax.transAxes)
                handles,labels=ax.get_legend_handles_labels()
                if handles and valid: ax.legend(handles,labels,fontsize=6,loc='best')
                if name=='paired_changes':ax.axhline(0,color='gray',linewidth=.8)
                elif name in ('hit_rate','capacity','hot_retention','recovery'):ax.set_ylim(0,1)
                elif name in ('actual_selects','modeled_reads'):ax.set_ylim(0,1000)
                elif name=='tradeoffs':ax.set_xlim(0,1);ax.set_ylim(0,1000)
                else:ax.set_ylim(bottom=0)
                ax.grid(alpha=.2)
            if report['purpose'] != 'official': fig.text(.5,.5,'DEVELOPMENT ONLY',ha='center',rotation=22,fontsize=24,color='gray',alpha=.23)
            for suffix in ('png','svg'):
                path=output/f'{layer}_{name}.{suffix}';path.parent.mkdir(parents=True,exist_ok=True)
                fig.savefig(path,dpi=160,metadata={'Creator':'seminar-cache-pollution S6'} if suffix=='svg' else None); files.append(path)
            plt.close(fig)
            mapping.append(dict(layer=layer,figure=name,title=title,xlabel=xlabel,ylabel=ylabel,facets=keys,spread='minimum–maximum of per-run values',watermark='DEVELOPMENT ONLY' if report['purpose'] != 'official' else None,points=points))
    publish(output/'plot_data.json',canonical(dict(styles=STYLES,figures=mapping)))
    return files
