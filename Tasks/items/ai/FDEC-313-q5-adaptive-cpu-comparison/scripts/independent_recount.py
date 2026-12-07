#!/usr/bin/env python3
"""Independent in-memory recount; inputs and trace parser must be authenticated.

recount(cases, corpus, strict_parse) returns (private, public). The cases mapping
has exactly small, large, adaptive and long; each value supplies JSONL ``data``
as bytes, ``log`` as text, and authenticated ``metrics`` and ``resources``
mappings in the case-runner format. Corpus is the authenticated 25-row list in
index order; strict_parse accepts serialized JSON and returns its parsed object.

The private result contains per-case aggregate counts and both pair comparisons.
It includes single-long outcome properties and must remain private. The public
candidate contains short aggregates, the short comparison, and only selected
long resource measurements. Extra independent diagnostics in per-case summaries
are intentionally not byte-identical to the primary aggregate's schema. Compare
corresponding named fields, not whole documents. Outputs contain no raw results.

No filesystem or network access is performed. The caller must enforce isolation,
bind all bytes and metrics to terminal proofs, and separately pin and verify the
strict parser and shared trace_parser. Trace semantics are not independent of
that shared parser. JSON object equality is structural, not wire-byte equality.
"""
import json
import math
import re
import statistics

import trace_parser

MODES = ('small', 'large', 'adaptive', 'long')
ASSESSMENTS = ('unknown', 'clear', 'flagged')
FIELDS = ('spam', 'phishing', 'malware')
EVENTS = ('low', 'high', 'max', 'oom', 'oom_kill', 'oom_group_kill')


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def _nonfinite(_):
    raise ValueError('nonfinite JSON value')


def _finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value) and value >= 0
    except OverflowError:
        return False


def _parse(data):
    if not isinstance(data, bytes) or len(data) > 2 * 1024 * 1024:
        raise ValueError('invalid JSONL input')
    parts = data.split(b'\n')
    records, invalid = [], False
    for number, line in enumerate(parts[:-1]):
        try:
            if number >= 26 or not line:
                raise ValueError('invalid line')
            value = json.loads(line.decode('utf-8'), object_pairs_hook=_unique, parse_constant=_nonfinite)
            pending, count = [(value, 0)], 0
            while pending:
                item, depth = pending.pop()
                count += 1
                if depth > 64 or count > 100000:
                    raise ValueError('record too complex')
                if isinstance(item, dict):
                    pending.extend((v, depth + 1) for v in item.values())
                elif isinstance(item, list):
                    pending.extend((v, depth + 1) for v in item)
                elif isinstance(item, float) and not math.isfinite(item):
                    raise ValueError('nonfinite number')
            if not isinstance(value, dict):
                raise ValueError('nonobject record')
            records.append(value)
        except (ValueError, UnicodeError, RecursionError):
            invalid = True
            break
    return records, invalid, bool(parts[-1]), len(parts) - 1


def _resources(metrics, resources):
    if not isinstance(metrics, dict) or not isinstance(resources, dict):
        raise ValueError('invalid resource proof')
    if (metrics.get('outcome') not in ('success', 'failure', 'timeout')
            or type(metrics.get('returncode')) is not int
            or not _finite(metrics.get('elapsed_seconds'))
            or type(metrics.get('child_peak_rss_bytes')) is not int or metrics['child_peak_rss_bytes'] < 0
            or type(resources.get('cgroup_peak_bytes')) is not int or resources['cgroup_peak_bytes'] <= 0
            or not isinstance(resources.get('memory_events'), dict)):
        raise ValueError('invalid resource proof')
    events = {key: resources['memory_events'][key] for key in EVENTS if key in resources['memory_events']}
    if any(type(value) is not int or value < 0 for value in events.values()):
        raise ValueError('invalid memory events')
    return {'child_outcome': metrics['outcome'], 'child_returncode': metrics['returncode'],
            'child_elapsed_seconds': metrics['elapsed_seconds'], 'child_peak_rss_bytes': metrics['child_peak_rss_bytes'],
            'cgroup_peak_bytes': resources['cgroup_peak_bytes'], 'memory_events': events}


def _case(mode, supplied, corpus, strict_parse):
    if not isinstance(supplied, dict) or not isinstance(supplied.get('log'), str):
        raise ValueError('invalid case')
    metrics = supplied.get('metrics')
    result = _resources(metrics, supplied.get('resources'))
    rows, bad_file, partial, line_count = _parse(supplied.get('data'))
    expected = list(range(24)) if mode in ('small', 'large') else [24]
    context = 1280 if mode in ('small', 'adaptive') else 2048
    requests = [r for r in rows if r.get('kind') == 'request']
    indices = [r.get('index') for r in requests]
    recognized = [i for i in indices if type(i) is int and i in expected]
    counts = {'expected': len(expected), 'observed': len(set(recognized)), 'errors': 0,
              'missing': len(expected) - len(set(recognized)), 'invalid': 0, 'trace_unconfirmed': 0,
              'schema_valid': 0, 'all_roles_completed': 0, 'fallback': 0,
              'raw_errors': sum(r.get('outcome') == 'error' for r in requests),
              'duplicate_indices': len(recognized) - len(set(recognized)),
              'unexpected_indices': len(indices) - len(recognized)}
    start = rows[0] if rows else {}
    start_ok = (start.get('kind') == 'start' and start.get('mode') == mode
                and type(start.get('mask')) is int and start['mask'] == 7
                and type(start.get('threads')) is int and start['threads'] == 2
                and type(start.get('context')) is int and start['context'] == context
                and start.get('stub') is False and start.get('test_authority') is True)
    counts['invalid_start'] = not start_ok
    complete = (start_ok and not bad_file and not partial and indices == expected
                and len(rows) == len(expected) + 2
                and rows[-1] == {'kind': 'complete', 'requests': len(expected), 'snapshot_released': True}
                and type(rows[-1]['requests']) is int and rows[-1]['snapshot_released'] is True
                and metrics['outcome'] == 'success' and metrics['returncode'] == 0)
    log = supplied['log']
    cache_ok, traces = False, {}
    if start_ok and not counts['duplicate_indices'] and not counts['unexpected_indices']:
        try:
            markers = list(re.finditer(r'^FDEC313 request index=(\d+)$', log, re.M))
            seen = [int(m.group(1)) for m in markers]
            if indices != expected[:len(indices)] or seen[:len(indices)] != indices or len(seen) > len(indices) + 1:
                raise ValueError('request trace mismatch')
            if len(seen) > len(indices):
                if len(indices) >= len(expected) or seen[-1] != expected[len(indices)]:
                    raise ValueError('invalid unfinished request')
                log = log[:markers[-1].start()]
            trace_parser.check_cache(log, 3 if mode == 'adaptive' else 1)
            traces = trace_parser.records(log, indices)
            cache_ok = True
        except (ValueError, TypeError, RuntimeError):
            pass
    valid = {}
    if start_ok and not counts['duplicate_indices'] and not counts['unexpected_indices']:
        for row in requests:
            i = row['index']
            if (row.get('group') != corpus[i].get('group') or type(row.get('native_decode_calls')) is not int
                    or row['native_decode_calls'] < 0 or not _finite(row.get('seconds'))
                    or any(type(row.get(k)) is not int or row[k] < 0 for k in ('rss_kib', 'hwm_kib'))):
                counts['invalid'] += 1
                continue
            if row.get('outcome') == 'error' and isinstance(row.get('error'), str) and 'result' not in row:
                counts['errors'] += 1
            elif row.get('outcome') != 'schema_valid' or not isinstance(row.get('result'), dict):
                counts['invalid'] += 1
                continue
            else:
                try:
                    obj = row['result']
                    if strict_parse(json.dumps(obj, separators=(',', ':'))) != obj:
                        raise ValueError('strict parser mismatch')
                    security = obj.get('security')
                    if not isinstance(security, dict) or any(security.get(f) not in ASSESSMENTS for f in FIELDS):
                        raise ValueError('invalid security fields')
                except Exception:
                    counts['invalid'] += 1
                    continue
            try:
                trace_parser.check_result_trace(mode, row, traces[i])
            except (KeyError, ValueError, RuntimeError, TypeError):
                counts['trace_unconfirmed'] += 1
                continue
            if row['outcome'] == 'schema_valid' and cache_ok:
                valid[i] = row['result']
                counts['schema_valid'] += 1
                if trace_parser.all_roles_completed(mode, row, traces[i]):
                    counts['all_roles_completed'] += 1
                else:
                    counts['fallback'] += 1
    pairing = (complete and cache_ok and len(valid) == len(expected)
               and not any(counts[k] for k in ('errors', 'invalid', 'trace_unconfirmed')))
    counts.update(case_complete=complete, cache_confirmed=cache_ok, pairing_eligible=pairing,
                  full_path_pairing_eligible=pairing and counts['all_roles_completed'] == len(expected),
                  record_file_invalid=bad_file, record_file_trailing_partial=partial,
                  record_file_complete_lines=line_count)
    durations = [r.get('seconds') for r in requests]
    rss, hwm = [[r.get(k) for r in requests] for k in ('rss_kib', 'hwm_kib')]
    if (any(not _finite(v) for v in durations)
            or any(type(v) is not int or v < 0 for v in rss + hwm)):
        raise ValueError('invalid request measurements')
    verified = [r['seconds'] for r in requests if r.get('index') in valid]
    times = {key: start.get(key) for key in ('preparation_seconds', 'startup_seconds')}
    if any(key in start and not _finite(start[key]) for key in times):
        raise ValueError('invalid startup measurements')
    snapshot = start.get('snapshot_bytes')
    if snapshot is not None and (type(snapshot) is not int or snapshot < 0):
        raise ValueError('invalid snapshot size')
    result.update(counts, observed_request_count=len(durations),
                  observed_request_median_seconds=statistics.median(durations) if durations else None,
                  observed_request_max_seconds=max(durations) if durations else None,
                  observed_request_peak_rss_kib=max(rss) if rss else None,
                  observed_request_peak_hwm_kib=max(hwm) if hwm else None,
                  validated_request_count=len(verified),
                  validated_request_median_seconds=statistics.median(verified) if verified else None,
                  snapshot_bytes=snapshot, **times)
    return result, valid


def _pair(left, right, summaries, expected, transitions):
    common = set(left) & set(right) & set(expected)
    fields = {}
    for field in FIELDS:
        table = {a + '_to_' + b: 0 for a in ASSESSMENTS for b in ASSESSMENTS}
        for i in common:
            a, b = left[i]['security'][field], right[i]['security'][field]
            table[a + '_to_' + b] += 1
        fields[field] = {'comparable_pairs': len(common),
                         'identical_pairs': sum(table[x + '_to_' + x] for x in ASSESSMENTS)}
        if transitions:
            fields[field]['transitions'] = table
    full = common == set(expected) and all(s['pairing_eligible'] for s in summaries)
    return {'expected': len(expected), 'validated_pairs': len(common),
            'pairs_with_identical_result': sum(left[i] == right[i] for i in common),
            'pairs_with_identical_security': sum(left[i]['security'] == right[i]['security'] for i in common),
            'security_fields': fields, 'complete_pairing_eligible': full,
            'full_path_pairing_eligible': full and all(s['full_path_pairing_eligible'] for s in summaries)}


def recount(cases, corpus, strict_parse):
    """Return (private, public); never print either. Caller authenticates all inputs."""
    if (not isinstance(cases, dict) or set(cases) != set(MODES) or not isinstance(corpus, list)
            or len(corpus) != 25 or any(not isinstance(x, dict) or type(x.get('index')) is not int
                                        or x['index'] != i for i, x in enumerate(corpus))
            or not callable(strict_parse)):
        raise ValueError('invalid recount arguments')
    summaries, valid = {}, {}
    for mode in MODES:
        summaries[mode], valid[mode] = _case(mode, cases[mode], corpus, strict_parse)
    for label, pattern in (('large_open_millis', r'^FDEC313 phase=large_open_done owners=1 millis=(\d+)$'),
                           ('restore_millis', r'^FDEC313 phase=restore_done owners=1 context=1280 millis=(\d+)$')):
        observations = re.findall(pattern, cases['adaptive']['log'], re.M)
        summaries['adaptive'][label] = int(observations[0]) if len(observations) == 1 else None
    short = _pair(valid['small'], valid['large'], (summaries['small'], summaries['large']), range(24), True)
    long = _pair(valid['adaptive'], valid['long'], (summaries['adaptive'], summaries['long']), [24], False)
    private = {'cases': summaries, 'short_pair': short, 'long_pair': long}
    long_keys = ('child_elapsed_seconds', 'child_peak_rss_bytes', 'cgroup_peak_bytes', 'memory_events',
                 'observed_request_median_seconds', 'observed_request_max_seconds',
                 'observed_request_peak_rss_kib', 'observed_request_peak_hwm_kib',
                 'preparation_seconds', 'startup_seconds', 'snapshot_bytes')
    public = {'short_cases': {m: summaries[m].copy() for m in ('small', 'large')}, 'short_pair': short,
              'long_resources': {m: {k: summaries[m][k] for k in long_keys} for m in ('adaptive', 'long')}}
    for key in ('large_open_millis', 'restore_millis'):
        public['long_resources']['adaptive'][key] = summaries['adaptive'][key]
    return private, public
