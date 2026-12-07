#!/usr/bin/env python3
"""Summarize already verified private cases without returning individual results.

The caller must validate receipts, case files, terminal proofs, inputs, parser
and traces, and must independently recount before publishing any aggregates.
"""
import math
import re
import statistics

MODES = ('small', 'large', 'adaptive', 'long')


def finite(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def summary(case, expected):
    if not isinstance(case, dict) or set(case) != {'report', 'valid', 'rows', 'metrics', 'resources', 'log'}:
        raise ValueError('invalid case aggregate input')
    report, valid, rows = case['report'], case['valid'], case['rows']
    if not isinstance(report, dict) or not isinstance(valid, dict) or not isinstance(rows, list):
        raise ValueError('invalid case records')
    if any(type(index) is not int or index not in expected or not isinstance(value, dict) for index, value in valid.items()):
        raise ValueError('invalid private result mapping')
    counts = ('observed', 'schema_valid', 'all_roles_completed', 'errors', 'invalid', 'missing', 'fallback', 'trace_unconfirmed')
    flags = ('case_complete', 'cache_confirmed', 'pairing_eligible', 'full_path_pairing_eligible')
    if (any(type(report.get(key)) is not int or report[key] < 0 for key in counts)
            or any(type(report.get(key)) is not bool for key in flags)):
        raise ValueError('invalid case report')
    requests = [row for row in rows if isinstance(row, dict) and row.get('kind') == 'request']
    durations = [row.get('seconds') for row in requests]
    rss = [row.get('rss_kib') for row in requests]
    hwm = [row.get('hwm_kib') for row in requests]
    if (any(not finite(value) for value in durations)
            or any(type(value) is not int or value < 0 for value in rss + hwm)):
        raise ValueError('invalid request measurements')
    verified_durations = [row['seconds'] for row in requests if row.get('index') in valid]
    start = rows[0] if rows and isinstance(rows[0], dict) and rows[0].get('kind') == 'start' else {}
    if any(key in start and not finite(start[key]) for key in ('preparation_seconds', 'startup_seconds')):
        raise ValueError('invalid startup measurements')
    times = {key: start.get(key) for key in ('preparation_seconds', 'startup_seconds')}
    snapshot_bytes = start.get('snapshot_bytes')
    if snapshot_bytes is not None and (type(snapshot_bytes) is not int or snapshot_bytes < 0):
        raise ValueError('invalid snapshot measurement')
    metrics, resources = case['metrics'], case['resources']
    if (not isinstance(metrics, dict) or not isinstance(resources, dict) or not isinstance(case['log'], str)
            or metrics.get('outcome') not in ('success', 'failure', 'timeout')
            or type(metrics.get('returncode')) is not int or not finite(metrics.get('elapsed_seconds'))
            or type(metrics.get('child_peak_rss_bytes')) is not int or metrics['child_peak_rss_bytes'] < 0
            or type(resources.get('cgroup_peak_bytes')) is not int or resources['cgroup_peak_bytes'] <= 0
            or not isinstance(resources.get('memory_events'), dict)):
        raise ValueError('invalid resource evidence')
    event_names = ('low', 'high', 'max', 'oom', 'oom_kill', 'oom_group_kill')
    events = {key: resources['memory_events'][key] for key in event_names if key in resources['memory_events']}
    if any(type(value) is not int or value < 0 for value in events.values()):
        raise ValueError('invalid memory events')
    return {'expected': len(expected), 'observed': report.get('observed'), 'schema_valid': report.get('schema_valid'),
            'all_roles_completed': report.get('all_roles_completed'), 'errors': report.get('errors'),
            'invalid': report.get('invalid'), 'missing': report.get('missing'), 'fallback': report.get('fallback'),
            'trace_unconfirmed': report.get('trace_unconfirmed'), 'case_complete': report.get('case_complete'),
            'cache_confirmed': report.get('cache_confirmed'),
            'pairing_eligible': report.get('pairing_eligible'),
            'full_path_pairing_eligible': report.get('full_path_pairing_eligible'),
            'child_outcome': metrics.get('outcome'), 'child_returncode': metrics.get('returncode'),
            'child_elapsed_seconds': metrics.get('elapsed_seconds'),
            'child_peak_rss_bytes': metrics.get('child_peak_rss_bytes'),
            'cgroup_peak_bytes': resources.get('cgroup_peak_bytes'), 'memory_events': events,
            'observed_request_count': len(durations),
            'observed_request_median_seconds': statistics.median(durations) if durations else None,
            'observed_request_max_seconds': max(durations) if durations else None,
            'observed_request_peak_rss_kib': max(rss) if rss else None,
            'observed_request_peak_hwm_kib': max(hwm) if hwm else None,
            'validated_request_count': len(verified_durations),
            'validated_request_median_seconds': statistics.median(verified_durations) if verified_durations else None,
            'snapshot_bytes': snapshot_bytes, **times}


def paired(left, right, expected, include_transitions):
    common = set(left['valid']) & set(right['valid']) & set(expected)
    equal = sum(left['valid'][index] == right['valid'][index] for index in common)
    security = sum(isinstance(left['valid'][index].get('security'), dict)
                   and left['valid'][index].get('security') == right['valid'][index].get('security') for index in common)
    fields = {}
    for field in ('spam', 'phishing', 'malware'):
        comparable = [index for index in common if isinstance(left['valid'][index].get('security'), dict)
                      and isinstance(right['valid'][index].get('security'), dict)
                      and field in left['valid'][index]['security'] and field in right['valid'][index]['security']]
        fields[field] = {'comparable_pairs': len(comparable),
                         'identical_pairs': sum(left['valid'][index]['security'][field] == right['valid'][index]['security'][field]
                                                for index in comparable)}
        if include_transitions:
            allowed = ('unknown', 'clear', 'flagged')
            transitions = {source + '_to_' + target: 0 for source in allowed for target in allowed}
            for index in comparable:
                source, target = left['valid'][index]['security'][field], right['valid'][index]['security'][field]
                if source not in allowed or target not in allowed:
                    raise ValueError('invalid security assessment')
                transitions[source + '_to_' + target] += 1
            fields[field]['transitions'] = transitions
    complete = (common == set(expected) and all(case['report'].get('pairing_eligible') is True
                and case['report'].get('case_complete') is True and case['report'].get('cache_confirmed') is True
                and case['report'].get('observed') == len(expected)
                and case['report'].get('schema_valid') == len(expected)
                and all(case['report'].get(key) == 0 for key in ('missing', 'errors', 'invalid', 'trace_unconfirmed'))
                and case['metrics'].get('outcome') == 'success' and case['metrics'].get('returncode') == 0
                for case in (left, right)))
    full_path = (complete and all(case['report'].get('full_path_pairing_eligible') is True
                 and case['report'].get('all_roles_completed') == len(expected)
                 and case['report'].get('fallback') == 0 for case in (left, right)))
    return {'expected': len(expected), 'validated_pairs': len(common), 'pairs_with_identical_result': equal,
            'pairs_with_identical_security': security, 'security_fields': fields,
            'complete_pairing_eligible': complete, 'full_path_pairing_eligible': full_path}


def aggregate(cases):
    if not isinstance(cases, dict) or set(cases) != set(MODES):
        raise ValueError('four cases required')
    short, long = list(range(24)), [24]
    result = {'cases': {mode: summary(cases[mode], short if mode in ('small', 'large') else long) for mode in MODES},
              'short_pair': paired(cases['small'], cases['large'], short, True),
              'long_pair': paired(cases['adaptive'], cases['long'], long, False)}
    for label, expression in (('large_open_millis', r'^FDEC313 phase=large_open_done owners=1 millis=(\d+)$'),
                              ('restore_millis', r'^FDEC313 phase=restore_done owners=1 context=1280 millis=(\d+)$')):
        matches = re.findall(expression, cases['adaptive']['log'], re.M)
        result['cases']['adaptive'][label] = int(matches[0]) if len(matches) == 1 else None
    return result


def public_summary(verified_aggregate):
    """Select public aggregates after independent verification, never long outcomes.

    The argument must be the exact output of ``aggregate`` over authenticated
    cases. This function is not itself a provenance or privacy review.
    """
    if not isinstance(verified_aggregate, dict) or set(verified_aggregate) != {'cases', 'short_pair', 'long_pair'}:
        raise ValueError('invalid private aggregate')
    cases = verified_aggregate['cases']
    if not isinstance(cases, dict) or set(cases) != set(MODES):
        raise ValueError('invalid private cases')
    long_keys = ('child_elapsed_seconds', 'child_peak_rss_bytes', 'cgroup_peak_bytes', 'memory_events',
                 'observed_request_median_seconds', 'observed_request_max_seconds',
                 'observed_request_peak_rss_kib', 'observed_request_peak_hwm_kib',
                 'preparation_seconds', 'startup_seconds', 'snapshot_bytes')
    long_resources = {mode: {key: cases[mode][key] for key in long_keys} for mode in ('adaptive', 'long')}
    for key in ('large_open_millis', 'restore_millis'):
        long_resources['adaptive'][key] = cases['adaptive'][key]
    return {'short_cases': {mode: cases[mode] for mode in ('small', 'large')},
            'short_pair': verified_aggregate['short_pair'], 'long_resources': long_resources}
