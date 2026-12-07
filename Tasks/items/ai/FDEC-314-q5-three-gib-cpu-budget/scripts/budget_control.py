#!/usr/bin/env python3
"""Pure controls for a private 3 GiB CPU measurement; no model access."""
import json
import math
import re

LIMIT = 3 * 1024**3
MEMORY_KEYS = ('anon', 'file', 'shmem')
EVENT_KEYS = ('low', 'high', 'max', 'oom', 'oom_kill', 'oom_group_kill')
REQUIRED_EVENTS = ('max', 'oom', 'oom_kill')
UNITS = ('fdec314-preflight-v1', 'fdec314-short-v1', 'fdec314-long-v1')
ROOT = '/root/fdec314-q5-three-gib-20261207'
LIVE_PROPERTIES = {
    'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'running',
    'CPUQuotaPerSecUSec': '2s', 'MemoryMax': str(LIMIT), 'MemorySwapMax': '0',
    'TasksMax': '128', 'UMask': '0077', 'LimitCORE': '0', 'StandardInput': 'null',
    'StandardOutput': 'null', 'StandardError': 'null', 'User': 'root',
    'ReadWritePaths': ROOT, 'PrivateNetwork': 'yes', 'PrivateTmp': 'yes',
    'ProtectSystem': 'strict', 'NoNewPrivileges': 'yes', 'Restart': 'no',
    'RestrictAddressFamilies': 'AF_ALG',
}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate field')
        result[key] = value
    return result


def validate_gate(data, unit, pid, nonce, manifest):
    if (unit not in UNITS or type(pid) is not int or not 1 < pid <= 4294967295
            or any(not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{64}', value) is None
                   for value in (nonce, manifest)) or not isinstance(data, bytes) or len(data) > 2048):
        raise ValueError('invalid gate identity')
    value = json.loads(data, object_pairs_hook=unique)
    fields = {'schema', 'unit', 'pid', 'nonce', 'manifest', 'invocation'}
    if (not isinstance(value, dict) or set(value) != fields or value['schema'] != 'fdec314-gate/v1'
            or value['unit'] != unit or type(value['pid']) is not int or value['pid'] != pid
            or value['nonce'] != nonce or value['manifest'] != manifest
            or not isinstance(value['invocation'], str) or re.fullmatch(r'[0-9a-f]{32}', value['invocation']) is None):
        raise ValueError('gate does not bind the live process')
    return value['invocation']


def limits_ok(memory, swap, cpu, pids):
    try:
        quota, period = map(int, cpu.split())
        return (int(memory) == LIMIT and int(swap) == 0 and quota > 0 and period > 0
                and quota <= 2 * period and 0 < int(pids) <= 128)
    except (TypeError, ValueError):
        return False


def validate_live(fields, unit, runtime):
    if (unit not in UNITS or runtime not in ('30min', '1h 30min', '3h') or not isinstance(fields, dict)
            or set(fields) != set(LIVE_PROPERTIES) | {'RuntimeMaxUSec', 'MainPID', 'ControlGroup', 'InvocationID'}):
        raise ValueError('invalid live unit')
    expected = LIVE_PROPERTIES
    if any(fields.get(key) != value for key, value in expected.items()) or fields['RuntimeMaxUSec'] != runtime:
        raise ValueError('live unit limits differ')
    pid = fields['MainPID']
    if (fields['ControlGroup'] != '/system.slice/' + unit + '.service' or not isinstance(pid, str)
            or not pid.isascii() or not pid.isdigit() or len(pid) > 10 or not 1 < int(pid) <= 4294967295
            or not isinstance(fields['InvocationID'], str)
            or re.fullmatch(r'[0-9a-f]{32}', fields['InvocationID']) is None):
        raise ValueError('live unit identity differs')
    return int(pid)


def counters(text, selected, required):
    if not isinstance(text, str) or len(text) > 131072:
        raise ValueError('invalid counters')
    values = {}
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 2 or fields[0] in values or not fields[1].isascii() or not fields[1].isdigit():
            raise ValueError('invalid or duplicate counter')
        values[fields[0]] = int(fields[1])
    if any(key not in values for key in required):
        raise ValueError('required counter missing')
    return {key: values[key] for key in selected if key in values}


def pressure(text):
    if not isinstance(text, str) or len(text) > 4096:
        raise ValueError('invalid pressure')
    result = {}
    for line in text.splitlines():
        words = line.split()
        if len(words) != 5 or words[0] not in ('some', 'full') or words[0] in result:
            raise ValueError('invalid pressure row')
        fields = {}
        for word in words[1:]:
            key, separator, value = word.partition('=')
            if not separator or key in fields:
                raise ValueError('invalid pressure field')
            fields[key] = value
        if set(fields) != {'avg10', 'avg60', 'avg300', 'total'} or not fields['total'].isascii() or not fields['total'].isdigit():
            raise ValueError('invalid pressure fields')
        averages = {key: float(fields[key]) for key in ('avg10', 'avg60', 'avg300')}
        if any(not math.isfinite(value) or not 0 <= value <= 100 for value in averages.values()):
            raise ValueError('invalid pressure average')
        result[words[0]] = {**averages, 'total': int(fields['total'])}
    if set(result) != {'some', 'full'}:
        raise ValueError('incomplete pressure')
    return result


def sample(current, peak, events, memory_stat, psi):
    try:
        current_bytes, peak_bytes = int(current), int(peak)
    except (TypeError, ValueError):
        raise ValueError('invalid memory size') from None
    if current_bytes < 0 or peak_bytes <= 0 or current_bytes > peak_bytes:
        raise ValueError('invalid memory sample')
    return {'current_bytes': current_bytes, 'peak_bytes': peak_bytes,
            'events': counters(events, EVENT_KEYS, REQUIRED_EVENTS),
            'memory_stat': counters(memory_stat, MEMORY_KEYS, MEMORY_KEYS),
            'pressure': pressure(psi)}


def validate_sample(value):
    if (not isinstance(value, dict) or set(value) != {'current_bytes', 'peak_bytes', 'events', 'memory_stat', 'pressure'}
            or type(value['current_bytes']) is not int or type(value['peak_bytes']) is not int
            or value['current_bytes'] < 0 or value['peak_bytes'] <= 0 or value['current_bytes'] > value['peak_bytes']
            or not isinstance(value['events'], dict) or not set(REQUIRED_EVENTS).issubset(value['events'])
            or not set(value['events']).issubset(EVENT_KEYS)
            or any(type(item) is not int or item < 0 for item in value['events'].values())
            or not isinstance(value['memory_stat'], dict) or set(value['memory_stat']) != set(MEMORY_KEYS)
            or any(type(item) is not int or item < 0 for item in value['memory_stat'].values())
            or not isinstance(value['pressure'], dict) or set(value['pressure']) != {'some', 'full'}):
        raise ValueError('invalid retained memory sample')
    for row in value['pressure'].values():
        if (not isinstance(row, dict) or set(row) != {'avg10', 'avg60', 'avg300', 'total'}
                or type(row['total']) is not int or row['total'] < 0
                or any(type(row[key]) not in (int, float) or not math.isfinite(row[key]) or not 0 <= row[key] <= 100
                       for key in ('avg10', 'avg60', 'avg300'))):
            raise ValueError('invalid retained pressure')
    return value


def classify(unit_result, child, report, events):
    """Classify record completion; never treat it as full-path success."""
    if unit_result not in ('success', 'failure', 'timeout', 'oom-kill', 'unknown'):
        raise ValueError('invalid outcome evidence')
    if events is None:
        return {'oom-kill': 'oom_kill', 'timeout': 'timeout', 'failure': 'failure'}.get(unit_result, 'unknown')
    if (not isinstance(events, dict)
            or any(type(events.get(key)) is not int or events[key] < 0 for key in REQUIRED_EVENTS)):
        raise ValueError('invalid outcome evidence')
    if unit_result == 'oom-kill' or events['oom_kill']:
        return 'oom_kill'
    if events['oom']:
        return 'oom_observed'
    if unit_result == 'timeout' or (isinstance(child, dict) and child.get('outcome') == 'timeout'):
        return 'timeout'
    if unit_result in ('failure', 'unknown'):
        return 'failure' if unit_result == 'failure' else 'unknown'
    if (not isinstance(child, dict) or child.get('outcome') != 'success'
            or type(child.get('returncode')) is not int or child.get('returncode') != 0
            or not isinstance(report, dict) or report.get('case_complete') is not True):
        return 'incomplete'
    return 'records_complete'


def full_path_ok(report, expected):
    """Require every matched request and role; record completeness is weaker."""
    if not isinstance(report, dict) or type(expected) is not int or expected not in (1, 24):
        return False
    counts = ('expected', 'observed', 'schema_valid', 'all_roles_completed')
    zeroes = ('errors', 'missing', 'invalid', 'trace_unconfirmed', 'fallback')
    return (all(type(report.get(key)) is int and report[key] == expected for key in counts)
            and all(type(report.get(key)) is int and report[key] == 0 for key in zeroes)
            and all(report.get(key) is True for key in ('case_complete', 'cache_confirmed', 'full_path_pairing_eligible'))
            and report.get('record_file_invalid') is False and report.get('record_file_trailing_partial') is False)
