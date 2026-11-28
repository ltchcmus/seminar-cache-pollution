"""Report exports, with every observation linked to raw evidence."""
from collections import defaultdict
import csv
import io
import json
import os
from pathlib import Path
import tempfile

from measure.recovery import recover, summarize
from measure.statistics import describe, difference

IDENTITY = ('layer','trace_id','capacity_fraction','scan_fraction','policy')


def publish(path, data):
    """Replace derived output atomically; raw evidence is never changed."""
    path = Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        temporary = Path(f.name); f.write(data); f.flush(); os.fsync(f.fileno())
    temporary.replace(path)


def csv_bytes(rows):
    rows = list(rows)
    out = io.StringIO(newline='')
    fields = list(dict.fromkeys(k for row in rows for k in row))
    if not fields: fields = ['unavailable_reason']
    writer = csv.DictWriter(out,fieldnames=fields,lineterminator='\n'); writer.writeheader()
    for row in rows:
        writer.writerow({k:json.dumps(v,ensure_ascii=False,separators=(',',':')) if isinstance(v,(list,dict)) else v for k,v in row.items()})
    return out.getvalue().encode('utf-8')


def unit(metric):
    if metric.endswith('_ns'): return 'ns'
    if metric.endswith('_s'): return 's'
    if metric.endswith('_ms'): return 'ms'
    if metric.endswith('_bytes') or metric in ('requested_bytes','hit_bytes'): return 'bytes'
    if 'per_1000' in metric: return 'reads/1000 requests'
    if metric == 'throughput_rps': return 'successful requests/s'
    if metric == 'cpu_s': return 's'
    if 'rate' in metric or metric.startswith('hot_retention'): return 'fraction'
    if metric == 'recovery_requests': return 'post requests'
    return 'count'


def condition(record):
    r = record['run']; d = r['scenario']
    return dict(layer=r['layer'],trace_id=d['trace_id'],capacity_fraction=d['capacity_fraction'],
                scan_fraction=d['scan_fraction'],policy=r['policy'],scenario_id=r['scenario_id'])


def recovery_paths(rows):
    return list(dict.fromkeys(
        path for row in rows for path in (row['raw_path'], row['control_path']) if path
    ))


def run_ids(paths, layer):
    return [Path(path).with_suffix('').relative_to(Path('raw') / layer).as_posix()
            for path in paths]


def tables(records, report):
    per_run, phases, windows, summaries, pairs, paired_summary, recoveries, recovery_summary, claims = ([] for _ in range(9))
    grouped = defaultdict(list)
    lookup = {(x['run']['scenario_id'],x['run']['policy'],x['run']['repeat']):x for x in records}
    from measure.reader import read, REPO, require
    control_metadata = read(REPO/'data/manifest.json')['scenario_metadata']
    for x in records:
        r = x['run']; c = condition(x)
        control_id = control_metadata[r['scenario_id']]['matched_control_id']
        control = lookup.get((control_id,r['policy'],r['repeat']))
        identity = (r['layer'],c['trace_id'],c['capacity_fraction'],r['policy'],r['repeat'],r['budget_bytes'],r['system_measurements']['input_provenance']['base_slice_sha256'])
        if control:
            cr = control['run']; cd = condition(control)
            ci = (cr['layer'],cd['trace_id'],cd['capacity_fraction'],cr['policy'],cr['repeat'],cr['budget_bytes'],cr['system_measurements']['input_provenance']['base_slice_sha256'])
        else: ci = None
        recovery = recover(x['windows'],control['windows'] if control else None,window_size=r['scenario']['recovery_window'],identity=identity,control_identity=ci)
        if r['recovery'] is not None:
            for k in ('recovery_requests','recovery_censored','zero_control_windows','post_window_hit_rate_gaps_pp'):
                require(r['recovery'][k] == recovery[k], 'tampered run recovery')
        recoveries.append(dict(**c,repeat=r['repeat'],run_id=f"{r['scenario_id']}/{r['policy']}/run_{r['repeat']}",control_path=control['path'] if control else '',raw_path=x['path'],unit='post requests',recovery_censor_limit=recovery['censor_limit'],recovery_window=r['scenario']['recovery_window'],recovery_threshold=.95,recovery_consecutive_windows=3,matched_control_scenario_id=control_id,**recovery))
        metrics = dict(x['metrics'],recovery_requests=recovery['recovery_requests'])
        for metric,value in metrics.items():
            row = dict(**c,repeat=r['repeat'],metric=metric,value=value,unit=unit(metric),raw_path=x['path'],
                       verification='raw-request-and-boundary-consistent' if metric not in ('cpu_s','peak_rss_bytes') else 'producer observation',
                       unavailable_reason=('not recovered; '+recovery['status'] if metric == 'recovery_requests' else 'not measured/applicable in this layer') if value is None else '')
            per_run.append(row); grouped[tuple(c[k] for k in IDENTITY)+(metric,)].append(row)
        for phase,d in r['phase_summaries'].items():
            for metric,value in d.items():
                if metric != 'unavailable_reasons': phases.append(dict(**c,repeat=r['repeat'],phase=phase,metric=metric,value=value,unit=unit(metric),raw_path=x['path'],unavailable_reason=d['unavailable_reasons'].get(metric,'')))
        for i,value in enumerate(x['windows']):
            windows.append(dict(**c,repeat=r['repeat'],window_index=i,end_offset_exclusive=(i+1)*r['scenario']['recovery_window'],hit_rate=value,control_hit_rate=control['windows'][i] if control else None,unit='fraction',raw_path=x['path'],control_path=control['path'] if control else '',recovery_status=recovery['status']))
    recovery_by_path = {row['raw_path']: row for row in recoveries}
    for key, rows in sorted(grouped.items()):
        first = rows[0]; metric = first['metric']
        row = {k:first[k] for k in (*IDENTITY,'scenario_id','metric','unit')}
        row.update(describe([v['value'] for v in rows]))
        row['method'] = 'per-run nearest rank, then Type 7 repeat distribution' if metric.startswith('latency_p') else ('conditional recovered-only Type 7' if metric == 'recovery_requests' else 'Type 7 repeat distribution')
        row['raw_paths'] = (recovery_paths(recovery_by_path[v['raw_path']] for v in rows)
                            if metric == 'recovery_requests' else [v['raw_path'] for v in rows])
        row['unavailable_reason'] = 'no valid observations; see per-run reasons' if row['n'] == 0 else ''
        summaries.append(row)
        claims.append(dict(claim_id=f'OBS{len(claims)+1:05d}',**row,statistic='median',value=row['median'],baseline='',change=first['policy'],sample_count=row['n'],source_run_ids=run_ids(row['raw_paths'], row['layer']),source_artifact_paths=row['raw_paths'],summary_row=len(summaries),figure_path='figures/plot_data.json',verification_status=report['status'],known_limitations=('DEVELOPMENT ONLY; not research conclusions; ' if report['purpose'] != 'official' else '')+'; '.join(report['limitations'])))
    # Each difference is formed inside its repeat before any distribution summary.
    row_lookup = {(v['scenario_id'],v['policy'],v['repeat'],v['metric']):v for v in per_run}
    paired_groups = defaultdict(list)
    for row in per_run:
        if row['policy'] not in ('lru_twohit','lfu_all'): continue
        baseline = row_lookup.get((row['scenario_id'],'lru_all',row['repeat'],row['metric']))
        if baseline is None: continue
        rate = row['unit'] == 'fraction'
        p = dict(**{k:row[k] for k in (*IDENTITY,'scenario_id','repeat','metric','unit')},baseline_policy='lru_all',baseline=baseline['value'],change=row['value'],baseline_path=baseline['raw_path'],change_path=row['raw_path'],**difference(baseline['value'],row['value'],rate=rate))
        p['relative_unavailable_reason'] = 'zero baseline' if baseline['value'] == 0 else 'missing observation' if baseline['value'] is None or row['value'] is None else ''
        pairs.append(p); paired_groups[tuple(p[k] for k in IDENTITY)+(p['metric'],)].append(p)
    for key,rows in sorted(paired_groups.items()):
        paths = [p for row in rows for p in (row['baseline_path'], row['change_path'])]
        if rows[0]['metric'] == 'recovery_requests':
            paths = recovery_paths(recovery_by_path[p] for p in paths)
        for statistic in ('delta','percentage_points','relative_change_pct','reduction_pct'):
            paired_summary.append(dict(**{k:rows[0][k] for k in (*IDENTITY,'scenario_id','metric')},statistic=statistic,unit='percentage points' if statistic == 'percentage_points' else '%' if statistic.endswith('_pct') else rows[0]['unit'],**describe([r[statistic] for r in rows],signed=True),raw_paths=paths))
    rg = defaultdict(list)
    for row in recoveries: rg[tuple(row[k] for k in IDENTITY)].append(row)
    for _,rows in sorted(rg.items()):
        s = summarize(rows); dist = s.pop('conditional_recovered')
        recovery_summary.append(dict(**{k:rows[0][k] for k in (*IDENTITY,'scenario_id')},unit='post requests',**s,**{'conditional_'+k:v for k,v in dist.items()},conditional_unavailable_reason='no recovered runs' if not dist['n'] else '',raw_paths=recovery_paths(rows)))
    for claim in claims: claim['summary_file'] = 'evaluation/summary.csv'
    limits = ('DEVELOPMENT ONLY; not research conclusions; ' if report['purpose'] != 'official' else '')+'; '.join(report['limitations'])
    for i,row in enumerate(paired_summary,1):
        claims.append(dict(claim_id=f'OBS{len(claims)+1:05d}',**{k:row[k] for k in (*IDENTITY,'scenario_id','unit')},
                           metric=row['metric']+':'+row['statistic'],statistic='median paired '+row['statistic'],value=row['median'],
                           baseline='lru_all',change=row['policy'],sample_count=row['n'],spread=row['spread'],
                           raw_paths=row['raw_paths'],source_artifact_paths=row['raw_paths'],
                           source_run_ids=run_ids(row['raw_paths'], row['layer']),
                           method='form each paired difference before Type 7 repeat distribution',summary_file='evaluation/paired_summary.csv',summary_row=i,
                           figure_path='figures/plot_data.json',verification_status=report['status'],known_limitations=limits))
    for i,row in enumerate(recovery_summary,1):
        for metric in ('recovered_runs','censored_runs','unavailable_runs','recovery_rate','conditional_median'):
            claims.append(dict(claim_id=f'OBS{len(claims)+1:05d}',**{k:row[k] for k in (*IDENTITY,'scenario_id')},metric=metric,
                               unit='fraction' if metric=='recovery_rate' else 'post requests' if metric=='conditional_median' else 'runs',
                               statistic='recovered-only median' if metric=='conditional_median' else 'matched-control count/rate',value=row[metric],
                               baseline='matched same-policy zero-scan control',change=row['policy'],sample_count=row['recovered_runs'] if metric=='conditional_median' else row['recovered_runs']+row['censored_runs'] if metric=='recovery_rate' else row['total_runs'],spread=row['conditional_spread'] if metric=='conditional_median' else None,
                               raw_paths=row['raw_paths'],source_artifact_paths=row['raw_paths'],
                               source_run_ids=run_ids(row['raw_paths'], row['layer']),
                               method='no imputation; conditional recovered-only distribution; unavailable controls separate',summary_file='evaluation/recovery_summary.csv',summary_row=i,
                               figure_path='figures/plot_data.json',verification_status=report['status'],known_limitations=limits))
    return {'per_run_metrics.csv':per_run,'phase_metrics.csv':phases,'phase_windows.csv':windows,'summary.csv':summaries,
            'paired_comparisons.csv':pairs,'paired_summary.csv':paired_summary,'recovery.csv':recoveries,'recovery_summary.csv':recovery_summary,'claims.csv':claims}


def markdown_bytes(exported, report):
    text = '# '+report['status']+'\n\n'+('DEVELOPMENT ONLY — no official conclusions.\n\n' if report['purpose'] != 'official' else '')
    text += '|Layer|Scenario|Policy|Metric|Median|Min|Max|IQR|n|Unit|\n|---|---|---|---|---:|---:|---:|---:|---:|---|\n'
    for row in exported['summary.csv']:
        if row['metric'] in ('hit_rate','db_select_attempts_per_1000','modeled_backend_reads_per_1000','latency_p95_ms','recovery_requests'):
            text += '|'+ '|'.join(str(row[k]) if row[k] is not None else 'unavailable' for k in ('layer','scenario_id','policy','metric','median','minimum','maximum','iqr','n','unit'))+'|\n'
    return text.encode('utf-8')


def run(results_dir: Path, *, audit=None) -> Path:
    from measure.verify import inferred_profile, inspect, scoped_report
    from measure.reader import canonical
    records,report = audit if audit is not None else inspect(results_dir,profile=inferred_profile(results_dir))
    out = Path(results_dir)/'evaluation'
    exported = tables(records,report)
    for name,rows in exported.items():
        publish(out/name,csv_bytes(rows))
        if name in ('summary.csv','phase_windows.csv','claims.csv'): publish(Path(results_dir)/name,csv_bytes(rows))
    publish(out/'tables.md', markdown_bytes(exported, report))
    publish(Path(results_dir)/'verification.json',canonical(scoped_report(report, 'tables')))
    return out
