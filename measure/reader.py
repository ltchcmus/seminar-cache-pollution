"""Streaming evidence audit. Does not import simulator, driver, policies or producer verifier."""
from collections import Counter
import csv
import gzip
import hashlib
import io
import itertools
import json
import math
from pathlib import Path

from jsonschema import Draft202012Validator
from measure.statistics import nearest_rank, number, ratio

REPO = Path(__file__).resolve().parents[1]
PHASES = ('warmup', 'pre', 'scan', 'post')
COUNTERS = ('requests hits misses completed_misses admissions admission_rejects admission_rejects_first_touch '
            'admission_rejects_oversized_resident admission_rejects_oversized_ghost duplicate_completions '
            'evictions evicted_bytes ghost_evictions ghost_evicted_bytes').split()
SCHEMA = json.loads((REPO/'docs/schemas/contract.schema.json').read_text(encoding='utf-8'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, f'duplicate JSON key: {key}')
        out[key] = value
    return out


def decode(text):
    return json.loads(text, object_pairs_hook=_pairs,
                      parse_constant=lambda v: (_ for _ in ()).throw(ValueError(f'nonfinite JSON {v}')))


def read(path):
    return decode(Path(path).read_text(encoding='utf-8'))


def canonical(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)+'\n').encode()


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def safe(root, name):
    root = Path(root).resolve()
    require(isinstance(name, str) and not Path(name).is_absolute(), 'invalid relative artifact path')
    p = (root/name).resolve()
    require(p.is_relative_to(root) and p != root, 'artifact path escapes root')
    return p


def validate(kind, value):
    Draft202012Validator({'$ref': f'#/$defs/{kind}', '$defs': SCHEMA['$defs']}).validate(value)


def lines(path):
    """One JSON object per terminated line; gzip EOF consumes/checks CRC."""
    opener = gzip.open if str(path).endswith('.gz') else open
    with opener(path, 'rt', encoding='utf-8', newline='') as stream:
        for line in stream:
            require(line.endswith('\n') and line.strip(), 'truncated/blank JSONL record')
            value = decode(line)
            require(isinstance(value, dict), 'JSONL record is not an object')
            yield value


def inventory(bundle):
    """Independent stored/logical checksum and exact file coverage verification."""
    manifest = bundle/'storage.json'
    if manifest.exists():
        env = read(manifest)
        require(env['storage_version'] == 1 and env['scientific_schema_version'] == 2, 'storage version')
        entries = env['files']
        require({p.name for p in bundle.iterdir() if p.is_file()} == set(entries)|{'storage.json'}, 'unlisted/missing artifact')
        for name, expected in entries.items():
            p = safe(bundle, name)
            require(p.is_file() and digest(p) == expected['stored_sha256'] and p.stat().st_size == expected['stored_bytes'], 'stored checksum/size mismatch')
            opener = gzip.open if name.endswith('.gz') else open
            h, size, records = hashlib.sha256(), 0, 0
            with opener(p, 'rb') as stream:
                for block in iter(lambda: stream.read(1024*1024), b''):
                    h.update(block); size += len(block); records += block.count(b'\n')
            require(h.hexdigest() == expected['logical_sha256'] and size == expected['logical_bytes'], 'logical checksum/size mismatch')
            if expected['records'] is not None:
                require(records == expected['records'], 'record inventory mismatch')
        return 'storage-v1 stored+logical checksums'
    # Historical S3 evidence is retained; never upgrade it to official provenance.
    entries = read(bundle/'integrity.json')
    require({p.name for p in bundle.iterdir() if p.is_file()} == set(entries)|{'integrity.json'}, 'legacy unlisted/missing artifact')
    for name, checksum in entries.items():
        require(digest(safe(bundle, name)) == checksum, 'legacy integrity checksum')
    return 'legacy stored checksums'


def memory(s, budget, policy):
    for k in COUNTERS+['resident_bytes', 'ghost_bytes', 'peak_logical_bytes']:
        require(type(s[k]) is int and s[k] >= 0, f'invalid counter {k}')
    require(s['requests'] == s['hits']+s['misses'], 'request counter identity')
    require(s['completed_misses'] == s['admissions']+s['admission_rejects']+s['duplicate_completions'], 'completion counter identity')
    require(s['completed_misses'] == s['misses'], 'successful serial miss completion identity')
    require(s['admission_rejects'] == sum(s[k] for k in COUNTERS if k.startswith('admission_rejects_')), 'reject counter identity')
    reserve = budget//10 if policy == 'lru_twohit' else 0
    require(s['resident_bytes'] <= budget-reserve and s['ghost_bytes'] <= reserve, 'resident/ghost budget invariant')
    require(s['resident_bytes']+s['ghost_bytes'] <= s['peak_logical_bytes'] <= budget, 'peak budget invariant')
    require(s['unused_ghost_reserve_bytes'] == reserve-s['ghost_bytes'], 'ghost reserve accounting')


def request(record):
    expected = SCHEMA['$defs']['request']['properties']
    require(set(record) == set(expected), 'request schema fields')
    for key in ('seq', 'size_bytes', 'is_scan'):
        require(type(record[key]) is int and record[key] >= 0, 'request integer type')
    require(type(record['hit']) is bool and record['is_scan'] in (0, 1), 'hit/scan types')
    require(isinstance(record['key'], str) and record['key'] and record['phase'] in PHASES, 'key/phase schema')
    require(isinstance(record['unavailable_reasons'], dict), 'request reasons schema')
    for key in ('db_select_attempted', 'db_select_ok'):
        require(record[key] is None or type(record[key]) is bool, 'SQL flag type')
    for key in ('scheduled_ns', 'start_ns', 'end_ns', 'policy_cpu_ns', 'status'):
        require(record[key] is None or type(record[key]) is int and record[key] >= (100 if key == 'status' else 0), 'request timestamp/status schema')
    for key in ('latency_ms', 'http_roundtrip_ms', 'service_ms', 'db_query_ms'):
        if record[key] is not None: number(record[key])
    for key, value in record.items():
        if value is None:
            require(bool(record['unavailable_reasons'].get(key)), f'missing null reason: {key}')


def check_run(root, summary_path, descriptor):
    run = read(summary_path)
    validate('run', run)
    require(run['status'] == 'ok' and not run['fixture_only'] and not run['error_messages'], 'failed/fixture run')
    require(run['scenario'] == descriptor, 'scenario descriptor drift')
    for key in ('scenario_id', 'layer', 'budget_bytes', 'config_sha256', 'workload_sha256', 'seed', 'actual_scan_fraction'):
        require(run[key] == descriptor[key], f'run identity {key}')
    require(run['policy'] in descriptor['policies'], 'wrong policy')
    relative = f"raw/{run['layer']}/{run['scenario_id']}/{run['policy']}/run_{run['repeat']}.json"
    require(summary_path.resolve() == safe(root, relative), 'run path/identity mismatch')
    bundle = summary_path.with_suffix('')
    integrity_level = inventory(bundle)
    snapshots = read(bundle/'snapshots.json')
    require(set(snapshots) == {'initial', 'after_warmup', 'after_pre', 'after_scan', 'after_post'}, 'boundary coverage')
    for s in snapshots.values():
        validate('snapshot', s); memory(s, run['budget_bytes'], run['policy'])
        require(not set(s['resident_keys']) & set(s['ghost_keys']), 'resident/ghost overlap')
        require(s['resident_bytes'] == sum(1024+64+len(k.encode()) for k in s['resident_keys']), 'resident logical cost')
        require(s['ghost_bytes'] == sum(32+len(k.encode()) for k in s['ghost_keys']), 'ghost logical cost')
    require(all(snapshots['initial'][k] == 0 for k in COUNTERS), 'initial counters not empty')
    req_path = safe(root, run['request_log'])
    require(req_path.parent == bundle.resolve(), 'request log outside bundle')
    auxiliary = bundle/('events.jsonl.gz' if run['layer'] == 'sim' else 'outcomes.jsonl.gz')
    if not auxiliary.exists(): auxiliary = auxiliary.with_suffix('')
    phase_data = {p: dict(request_count=0, successes=0, errors=0, hits=0, misses=0, requested_bytes=0, hit_bytes=0,
                          db_select_attempts=0, db_select_ok=0) for p in PHASES}
    latency = {p: [] for p in PHASES}
    peaks, previous, pre_counts, known = {}, snapshots['initial'], Counter(), set()
    window_hits = [0]*30
    wh = hashlib.sha256(b'seq,phase,key,size_bytes,is_scan,source_seq\n')
    offsets, acc = {}, 0
    for p in PHASES:
        offsets[p] = acc; acc += descriptor['phase_lengths'][p]
    total = 0
    for seq, pair in enumerate(itertools.zip_longest(lines(req_path), lines(auxiliary))):
        q, a = pair
        require(q is not None and a is not None, 'request/auxiliary count mismatch')
        request(q)
        phase = next(p for p in reversed(PHASES) if seq >= offsets[p])
        require(seq < acc and q['seq'] == seq and q['phase'] == phase and a['seq'] == seq and a['phase'] == phase, 'sequence/phase boundary')
        require(q['size_bytes'] == 1024 and (not q['is_scan'] or phase == 'scan'), 'workload size/scan phase')
        text = io.StringIO(newline=''); csv.writer(text, lineterminator='\n').writerow([seq, phase, q['key'], q['size_bytes'], q['is_scan'], '' if q['is_scan'] else seq]); wh.update(text.getvalue().encode())
        known.add(q['key'])
        if phase == 'pre': pre_counts[q['key']] += 1
        if phase == 'post': window_hits[(seq-offsets['post'])//descriptor['recovery_window']] += int(q['hit'])
        d = phase_data[phase]
        d['request_count'] += 1; d['requested_bytes'] += q['size_bytes']
        d['hits'] += int(q['hit']); d['misses'] += int(not q['hit']); d['hit_bytes'] += q['size_bytes']*int(q['hit'])
        success = run['layer'] == 'sim' or q['status'] == 200
        d['successes'] += int(success); d['errors'] += int(not success)
        payload = hashlib.sha256((hashlib.sha256(q['key'].encode()).digest()*32)).hexdigest()
        if run['layer'] == 'sim':
            require(all(q[k] is None for k in ('status','latency_ms','http_roundtrip_ms','service_ms','db_query_ms','scheduled_ns','start_ns','end_ns','db_select_attempted','db_select_ok')), 'SIM contains HTTP/DB observations')
            require(a['payload_sha256'] == payload, 'SIM payload checksum')
            current = a['scalars']; memory(current, run['budget_bytes'], run['policy'])
            require(all(current[k] >= previous[k] for k in COUNTERS), 'nonmonotonic counters')
            require(current['requests'] == seq+1 and current['hits']-previous['hits'] == int(q['hit']) and current['misses']-previous['misses'] == int(not q['hit']), 'event vs request counters')
            samples = [previous['resident_bytes']+previous['ghost_bytes']]
            for resident, ghost in a['memory_mutations']:
                reserve = run['budget_bytes']//10 if run['policy'] == 'lru_twohit' else 0
                require(type(resident) is int and type(ghost) is int and 0 <= resident <= run['budget_bytes']-reserve and 0 <= ghost <= reserve, 'mutation budget invariant')
                samples.append(resident+ghost)
            require(a['request_peak_logical_bytes'] == max(samples), 'request mutation peak')
            peaks[phase] = max(peaks.get(phase, 0), max(samples))
            require(current['peak_logical_bytes'] == max(previous['peak_logical_bytes'], max(samples)), 'global mutation peak')
            previous = current
            if seq+1 == offsets[phase]+descriptor['phase_lengths'][phase]:
                require(all(current[k] == snapshots['after_'+phase][k] for k in current), 'event vs boundary snapshot')
        else:
            require(q['db_select_attempted'] == (not q['hit']) and q['db_select_ok'] == (not q['hit']), 'SQL on hit or missing successful miss SQL')
            require(success and a['success'] and a['payload_integrity_ok'] and not a['errors'], 'unsuccessful HTTP outcome')
            require(a['actual_payload_sha256'] == a['expected_payload_sha256'] == payload and a['expected_size_bytes'] == 1024, 'HTTP payload integrity')
            require(q['scheduled_ns'] == q['start_ns'] and q['end_ns'] >= q['start_ns'], 'serial dispatch/timestamps')
            require(math.isclose(q['latency_ms'], (q['end_ns']-q['start_ns'])/1e6, abs_tol=1e-9) and q['latency_ms'] == q['http_roundtrip_ms'], 'HTTP latency timestamps')
            summary = run['phase_summaries'][phase]
            require(summary['wall_start_ns'] <= q['start_ns'] <= q['end_ns'] <= summary['wall_end_ns'], 'request outside phase timing')
            d['db_select_attempts'] += int(q['db_select_attempted']); d['db_select_ok'] += int(q['db_select_ok'])
            if success: latency[phase].append(q['latency_ms'])
        total += 1
    require(total == acc and wh.hexdigest() == run['workload_sha256'], 'workload count/checksum mismatch')
    for s in snapshots.values(): require(set(s['resident_keys']+s['ghost_keys']) <= known, 'snapshot unknown workload key')
    boundaries = read(bundle/'service_boundaries.json') if run['layer'] == 'db' else None
    sql = read(bundle/'sql.json') if run['layer'] == 'db' else None
    lifecycle = read(bundle/'lifecycle.json') if run['layer'] == 'db' else None
    if lifecycle:
        require(lifecycle['http_configuration']['retries'] == 0 and lifecycle['http_configuration']['concurrency'] == 1, 'unexpected retries/concurrency')
        require(lifecycle['prewarm']['cache_state'] == 'unchanged' and lifecycle['empty_after_prewarm']['requests'] == 0 and lifecycle['empty_after_prewarm']['resident_bytes'] == 0, 'prewarm/reset safety')
    before = snapshots['initial']
    last_end = None
    for phase in PHASES:
        s, d, after = run['phase_summaries'][phase], phase_data[phase], snapshots['after_'+phase]
        require(s['duration_s'] > 0 and (last_end is None or s['wall_start_ns'] >= last_end), 'phase overlap/zero duration')
        last_end = s['wall_end_ns']
        for k,v in s.items():
            if v is None: require(bool(s['unavailable_reasons'].get(k)), 'phase null lacks reason')
        for k, v in d.items():
            expected = None if run['layer'] == 'sim' and k.startswith('db_select') else v
            require(s[k] == expected, f'raw vs phase summary: {phase}/{k}')
        for out, key in [('admissions','admissions'),('rejects','admission_rejects'),('resident_evictions','evictions'), *[(k,k) for k in COUNTERS if k.startswith(('admission_rejects_', 'ghost_', 'evicted_', 'duplicate_'))]]:
            require(s[out] == after[key]-before[key], f'boundary counter mismatch {out}')
        require(after['hits']-before['hits'] == d['hits'] and after['requests']-before['requests'] == d['request_count'], 'boundary request counters')
        require(s['modeled_backend_reads'] == (d['misses'] if run['layer'] == 'sim' else None), 'modeled/actual reads separation')
        require(math.isclose(s['duration_s'], (s['wall_end_ns']-s['wall_start_ns'])/1e9, abs_tol=1e-9), 'phase duration')
        for pct in (50,95,99): require(s[f'latency_p{pct}_ms'] == nearest_rank(latency[phase], pct/100), 'phase percentile mismatch')
        if boundaries:
            b = boundaries[phase]
            require(b['opening_snapshot'] == before and b['closing_snapshot'] == after, 'service boundary identity')
            require(all(b['policy_deltas'][k] == after[k]-before[k] for k in COUNTERS), 'service policy deltas')
            require(b['database_deltas']['db_select_attempts'] == d['db_select_attempts'] and b['database_deltas']['db_select_ok'] == d['db_select_ok'], 'service SQL deltas')
            require(sql[phase]['after']['calls']-sql[phase]['before']['calls'] == sql[phase]['calls_delta'] == d['db_select_ok'], 'independent PostgreSQL call delta')
            require(s['peak_logical_bytes'] == b['peak_logical_bytes'] and max(before['resident_bytes']+before['ghost_bytes'],after['resident_bytes']+after['ghost_bytes']) <= s['peak_logical_bytes'] <= run['budget_bytes'], 'DB boundary peak')
        else: require(s['peak_logical_bytes'] == peaks[phase], 'SIM exact mutation phase peak')
        before = after
    require(math.isclose(run['measured_wall_s'], sum(run['phase_summaries'][p]['duration_s'] for p in PHASES[1:]), abs_tol=1e-9), 'measured wall boundaries')
    require(math.isclose(run['wall_s'],(run['phase_summaries']['post']['wall_end_ns']-run['phase_summaries']['warmup']['wall_start_ns'])/1e9,abs_tol=1e-9), 'full workload wall span')
    w = read(safe(root,run['window_log']))
    expected_windows = []
    size = descriptor['recovery_window']
    for i,hits in enumerate(window_hits):
        expected_windows.append(dict(window_index=i,start_offset=i*size,end_offset_exclusive=(i+1)*size,request_count=size,hits=hits,misses=size-hits,hit_rate=hits/size,complete=True))
    require(w['windows'] == expected_windows and w['window_size'] == size and w['scenario_id'] == run['scenario_id'] and w['policy'] == run['policy'] and w['repeat'] == run['repeat'], 'post windows mismatch')
    control_id = read(REPO/'data/manifest.json')['scenario_metadata'][run['scenario_id']]['matched_control_id']
    control_descriptor = next(d for d in read(REPO/'data/scenarios.json')['descriptors'] if d['scenario_id'] == control_id)
    require(w['matched_control'] == dict(scenario_id=control_id,workload_sha256=control_descriptor['workload_sha256'],repeat=run['repeat']), 'window control identity')
    hot = sorted(pre_counts,key=lambda k:(-pre_counts[k],k))[:math.ceil(len(pre_counts)*.01)]
    cached_pre = set(hot)&set(snapshots['after_pre']['resident_keys'])
    metrics_raw = read(bundle/'metrics.json')
    scientific = metrics_raw.get('scientific',metrics_raw)
    require(scientific['hot_set']['hot_keys'] == hot, 'hot set selection')
    retention = {}
    for p in PHASES[1:]:
        present = set(hot)&set(snapshots['after_'+p]['resident_keys'])
        value = ratio(len(cached_pre & present),len(cached_pre))
        h = scientific['hot_set']['boundaries'][p]
        require(h['present_hot_keys'] == sorted(present) and h['retained_from_pre'] == sorted(cached_pre & present) and h['retained_fraction'] == value, 'hot retention mismatch')
        retention[p] = value
    measured = {k:sum(phase_data[p][k] for p in PHASES[1:]) for k in phase_data['pre']}
    n = measured['request_count']
    measured.update(hit_rate=ratio(measured['hits'],n),miss_rate=ratio(measured['misses'],n),byte_hit_rate=ratio(measured['hit_bytes'],measured['requested_bytes']),failure_rate=ratio(measured['errors'],n),throughput_rps=ratio(measured['successes'],run['measured_wall_s']))
    for key in ('db_select_attempts','db_select_ok'):
        if run['layer'] == 'sim': measured[key] = None
    measured['modeled_backend_reads'] = measured['misses'] if run['layer'] == 'sim' else None
    for key in ('modeled_backend_reads','db_select_attempts','db_select_ok'):
        measured[key+'_per_1000'] = ratio(measured[key],n,1000) if measured[key] is not None else None
    for pct in (50,95,99): measured[f'latency_p{pct}_ms'] = nearest_rank(itertools.chain.from_iterable(latency[p] for p in PHASES[1:]),pct/100)
    for k in ('admissions','rejects','admission_rejects_first_touch','admission_rejects_oversized_resident','admission_rejects_oversized_ghost','duplicate_completions','resident_evictions','evicted_bytes','ghost_evictions','ghost_evicted_bytes','cpu_s'):
        values = [run['phase_summaries'][p][k] for p in PHASES[1:]]
        measured[k] = sum(values) if all(v is not None for v in values) else None
    measured.update(resident_bytes=before['resident_bytes'],ghost_bytes=before['ghost_bytes'],peak_logical_bytes=max(s['peak_logical_bytes'] for s in run['phase_summaries'].values()),measured_peak_logical_bytes=max(run['phase_summaries'][p]['peak_logical_bytes'] for p in PHASES[1:]),peak_rss_bytes=max((s['peak_rss_bytes'] for s in run['phase_summaries'].values() if s['peak_rss_bytes'] is not None),default=None))
    for p,v in retention.items(): measured['hot_retention_'+p] = v
    # Independently compare producer convenience totals as well as frozen run summaries.
    for scope, phases in [('all',PHASES),('measured',PHASES[1:])]:
        t = scientific['totals'][scope]
        for k in ('request_count','successes','errors','hits','misses','requested_bytes','hit_bytes'):
            require(t[k] == sum(phase_data[p][k] for p in phases), 'tampered metrics totals')
        expected = dict(hit_rate_pct=100*t['hits']/t['request_count'],byte_hit_rate_pct=100*t['hit_bytes']/t['requested_bytes'])
        if run['layer'] == 'sim':
            expected.update(modeled_backend_reads=t['misses'],modeled_backend_reads_per_1000=1000*t['misses']/t['request_count'])
            for k in ('admissions','rejects','admission_rejects_first_touch','admission_rejects_oversized_resident','admission_rejects_oversized_ghost','duplicate_completions','resident_evictions','evicted_bytes','ghost_evictions','ghost_evicted_bytes'):
                expected[k] = sum(run['phase_summaries'][p][k] for p in phases)
        else:
            expected.update(db_select_attempts=sum(phase_data[p]['db_select_attempts'] for p in phases),db_select_ok=sum(phase_data[p]['db_select_ok'] for p in phases),throughput_rps=t['successes']/sum(run['phase_summaries'][p]['duration_s'] for p in phases))
            expected['db_select_attempts_per_1000'] = 1000*expected['db_select_attempts']/t['request_count']
        for k,v in expected.items(): require(math.isclose(t[k],v,rel_tol=1e-12,abs_tol=1e-12), f'tampered convenience metric {k}')
    if run['layer'] == 'sim':
        require(scientific['final_scalars'] == {k:before[k] for k in scientific['final_scalars']} and scientific['overall_peak_logical_bytes'] == before['peak_logical_bytes'], 'SIM final convenience state')
        for p,s in run['phase_summaries'].items():
            end=snapshots['after_'+p]; pm=scientific['phase_metrics'][p]
            expected=dict(hit_rate_pct=100*s['hits']/s['request_count'],byte_hit_rate_pct=100*s['hit_bytes']/s['requested_bytes'],modeled_backend_reads_per_1000=1000*s['misses']/s['request_count'],end_resident_bytes=end['resident_bytes'],end_ghost_bytes=end['ghost_bytes'],end_logical_bytes=end['resident_bytes']+end['ghost_bytes'],peak_logical_bytes=s['peak_logical_bytes'])
            for k,v in expected.items():require(math.isclose(pm[k],v,rel_tol=1e-12,abs_tol=1e-12), 'SIM convenience phase metric')
    return dict(run=run,path=summary_path.relative_to(root).as_posix(),raw_sha256=digest(summary_path),
                metrics=measured,phases=phase_data,windows=[h/size for h in window_hits],retention=retention,
                lifecycle=lifecycle,integrity_level=integrity_level,
                limitation='CPU/RSS and DB intra-phase peaks are producer observations; checksums do not authenticate execution or hardware. SIM event stream is internally checked, not an independent policy replay.')
