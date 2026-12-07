#!/usr/bin/env python3
"""Account for complete and incomplete private cases without printing records.

The caller must separately authenticate inputs, terminal/resource proofs and
the strict parser implementation. The returned valid-result mapping is private
and must never be published; only verified aggregate counts may leave the VPS.
`case_complete` describes record and teardown completeness only, not model
quality, authorization, successful inference or acceptance.
"""
import json
import math
import re
import trace_parser


def finite_nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def confirmed_prefix(log, seen, indices):
    """Keep completed request traces, allowing one unfinished next request."""
    if seen != indices[:len(seen)]:
        raise ValueError('request records are not a prefix')
    markers = list(re.finditer(r'^FDEC313 request index=(\d+)$', log, re.M))
    observed = [int(item.group(1)) for item in markers]
    if observed[:len(seen)] != seen or len(observed) > len(seen) + 1:
        raise ValueError('request trace does not match completed records')
    if len(observed) == len(seen) + 1:
        if len(seen) >= len(indices) or observed[-1] != indices[len(seen)]:
            raise ValueError('unexpected unfinished request')
        return log[:markers[-1].start()]
    return log


def account(mode, rows, log, corpus, strict_parse):
    if mode not in ('small', 'large', 'adaptive', 'long'):
        raise ValueError('invalid case mode')
    indices = list(range(24)) if mode in ('small', 'large') else [24]
    context = 1280 if mode in ('small', 'adaptive') else 2048
    result = {'expected': len(indices), 'observed': 0, 'errors': 0,
              'missing': len(indices), 'invalid': 0, 'trace_unconfirmed': 0,
              'schema_valid': 0, 'all_roles_completed': 0, 'fallback': 0,
              'raw_errors': 0, 'duplicate_indices': 0, 'unexpected_indices': 0,
              'invalid_start': False, 'case_complete': False, 'cache_confirmed': False,
              'pairing_eligible': False, 'full_path_pairing_eligible': False}
    private_valid = {}
    if not isinstance(rows, list) or not isinstance(corpus, list) or len(corpus) != 25:
        raise ValueError('invalid case inputs')
    requests = [r for r in rows if isinstance(r, dict) and r.get('kind') == 'request']
    seen = [r.get('index') for r in requests]
    valid_indices = [index for index in seen if type(index) is int and index in indices]
    result['observed'] = len(set(valid_indices))
    result['missing'] = len(indices) - result['observed']
    result['duplicate_indices'] = len(valid_indices) - result['observed']
    result['unexpected_indices'] = len(seen) - len(valid_indices)
    result['raw_errors'] = sum(row.get('outcome') == 'error' for row in requests)
    if not rows or not isinstance(rows[0], dict):
        result['invalid_start'] = True
        return result, private_valid
    start = rows[0]
    if (start.get('kind') != 'start' or start.get('mode') != mode
            or start.get('mask') != 7 or start.get('threads') != 2
            or start.get('context') != context or start.get('stub') is not False
            or start.get('test_authority') is not True):
        result['invalid_start'] = True
        return result, private_valid
    if result['unexpected_indices'] or result['duplicate_indices']:
        return result, private_valid
    result['case_complete'] = (seen == indices and len(rows) == len(indices) + 2
                               and rows[-1] == {'kind': 'complete', 'requests': len(indices), 'snapshot_released': True})
    try:
        prefix = confirmed_prefix(log, seen, indices)
        trace_parser.check_cache(prefix, 3 if mode == 'adaptive' else 1)
        traces = trace_parser.records(prefix, seen)
        result['cache_confirmed'] = True
    except (RuntimeError, ValueError, TypeError):
        traces = {}
    for row in requests:
        index = row['index']
        if (row.get('group') != corpus[index].get('group')
                or type(row.get('native_decode_calls')) is not int or row['native_decode_calls'] < 0
                or not finite_nonnegative(row.get('seconds'))
                or type(row.get('rss_kib')) is not int or row['rss_kib'] < 0
                or type(row.get('hwm_kib')) is not int or row['hwm_kib'] < 0):
            result['invalid'] += 1
            continue
        outcome = row.get('outcome')
        if outcome == 'error' and isinstance(row.get('error'), str) and 'result' not in row:
            result['errors'] += 1
        elif outcome != 'schema_valid' or not isinstance(row.get('result'), dict):
            result['invalid'] += 1
            continue
        else:
            try:
                if strict_parse(json.dumps(row['result'], separators=(',', ':'))) != row['result']:
                    raise ValueError('strict parser mismatch')
            except Exception:
                result['invalid'] += 1
                continue
        trace = traces.get(index)
        try:
            if trace is None:
                raise RuntimeError('missing trace')
            trace_parser.check_result_trace(mode, row, trace)
        except (RuntimeError, ValueError, KeyError, TypeError):
            result['trace_unconfirmed'] += 1
            continue
        if outcome == 'schema_valid' and result['cache_confirmed']:
            result['schema_valid'] += 1
            private_valid[index] = row['result']
            if trace_parser.all_roles_completed(mode, row, trace):
                result['all_roles_completed'] += 1
            else:
                result['fallback'] += 1
    result['pairing_eligible'] = (result['case_complete'] and result['cache_confirmed']
                                  and result['schema_valid'] == len(indices)
                                  and not result['errors'] and not result['invalid']
                                  and not result['trace_unconfirmed'])
    result['full_path_pairing_eligible'] = (result['pairing_eligible']
                                            and result['all_roles_completed'] == len(indices))
    return result, private_valid
