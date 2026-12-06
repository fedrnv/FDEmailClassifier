#!/usr/bin/env python3
"""Independently recount private paired probe results; never print examples."""
import hashlib
import json
import math
import os
import resource
import stat
import statistics
import struct
from pathlib import Path

ROOT = Path('/root/fdec283-adapter-20261206')
OLD = Path('/root/fdec280-full-v4-20261205')
MODES = ('technical', 'technical-shared', 'separate', 'shared')
TOPICS = {'work', 'personal', 'finance', 'shopping', 'travel', 'social',
          'newsletters', 'marketing', 'education', 'health', 'legal', 'other'}
ASSESSMENTS = {'unknown', 'clear', 'flagged'}
HARNESS = {
    'run_case.py': '683d3cc8437e7f23d1426e1081c44fc0d2bc562084c5ddbd5a1df64d2dbfe780',
    'aggregate.py': '9692a31d0749f5ab2bd162fd9be0b875bbe6b09e194899dae8f7ea51fff7b81c',
    'build_probe.py': '02671cea191c370876e4fba78254f546bd312133bd440fcd5eae9c0f5b524014',
    'clean_gguf.py': '62486e74e3ab53a5b16178b00fd496603d50d88ee4941050be8e464cdcf8f317',
    'unit_state.py': '8b902d14a528c773a203085b3143500f0e19638bca9073265676a910e2e93756',
}


def directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid private directory')


def read(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid private file')
    return path.read_bytes()


def read_script(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid diagnostic script')
    return path.read_bytes()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    data = read(path)
    return json.loads(data), digest(data)


def binary(data):
    if not data.startswith(b'FDLORA1\0'):
        raise RuntimeError('invalid marker')
    offset = 8

    def unpack(fmt):
        nonlocal offset
        size = struct.calcsize(fmt)
        if offset + size > len(data):
            raise RuntimeError('truncated record')
        result = struct.unpack_from(fmt, data, offset)
        offset += size
        return result

    def security(phase):
        actual, code, count = unpack('<IiI')
        if actual != phase or count > 4096 or (code != 0 and count != 0):
            raise RuntimeError('invalid security record')
        values = unpack('<' + str(count) + 'f')
        if not all(math.isfinite(x) for x in values):
            raise RuntimeError('nonfinite security record')
        return code, values

    startup, = unpack('<Q')
    first = security(0)
    records = []
    positions = [(i, role, 0) for i in range(24) for role in (0, 1)]
    positions.extend((0, role, 1) for role in (0, 1, 0, 1))
    for wanted in positions:
        sample, role, iteration, code, ended, length, micros = unpack('<IIIiIIQ')
        if (sample, role, iteration) != wanted or ended not in (0, 1) or length > 16384 or offset + length > len(data):
            raise RuntimeError('invalid generation record')
        raw = data[offset:offset + length]
        offset += length
        records.append((code, ended, raw, micros))
    last = security(1)
    if offset != len(data):
        raise RuntimeError('trailing record data')
    return startup, first, records, last


def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def classify(record):
    code, ended, raw, _ = record
    if code != 0:
        return 'native_error', None
    if ended != 1:
        return 'unfinished', None
    try:
        value = json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=unique_pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError('constant')))
        if not isinstance(value, dict) or set(value) != {'schema_version', 'status', 'topics', 'priority', 'security', 'suggested_action'}:
            raise ValueError('fields')
        topics = value['topics']; security = value['security']; status = value['status']
        if value['schema_version'] != '1' or status not in ('classified', 'unknown', 'abstained'):
            raise ValueError('status')
        if not isinstance(topics, list) or len(topics) > 12 or any(not isinstance(x, str) or x not in TOPICS for x in topics) or len(set(topics)) != len(topics):
            raise ValueError('topics')
        if value['priority'] not in ('unknown', 'low', 'normal', 'high', 'urgent') or value['suggested_action'] not in ('none', 'review', 'reply', 'archive'):
            raise ValueError('fields')
        if not isinstance(security, dict) or set(security) != {'spam', 'phishing', 'malware'} or any(x not in ASSESSMENTS for x in security.values()):
            raise ValueError('security')
        if status == 'classified' and not topics:
            raise ValueError('classified')
        if status in ('unknown', 'abstained') and (topics or value['priority'] != 'unknown' or value['suggested_action'] != 'review'):
            raise ValueError('abstained')
        return 'valid', value
    except (ValueError, UnicodeError, TypeError):
        return 'invalid_schema', None


def feature_comparison(a, b, dimensions):
    code_a, vals_a = a; code_b, vals_b = b
    if code_a != 0 or code_b != 0 or len(vals_a) != dimensions or len(vals_b) != dimensions:
        return {'comparable': False, 'codes': [code_a, code_b], 'lengths': [len(vals_a), len(vals_b)]}
    maximum = max(abs(x - y) for x, y in zip(vals_a, vals_b))
    return {'comparable': True, 'dimensions': dimensions, 'max_abs_difference': maximum,
            'within_0_002': maximum < 0.002}


def check():
    if os.geteuid() != 0:
        raise RuntimeError('private root required')
    for path in (Path('/root'), ROOT, OLD):
        directory(path)
    matrix, _ = read_json(ROOT/'matrix.json')
    controls = matrix.get('cases')
    if matrix.get('phase') != 'complete' or matrix.get('real_mail') is not False or not isinstance(controls, list) or [c.get('mode') for c in controls] != list(MODES):
        raise RuntimeError('matrix incomplete')
    harness = matrix.get('harness_sha256')
    if harness != HARNESS:
        raise RuntimeError('harness inventory mismatch')
    for name, expected in harness.items():
        if digest(read_script(ROOT/name)) != expected:
            raise RuntimeError('harness changed')
    before, _ = read_json(OLD/'verification-before-final.json')
    after, _ = read_json(OLD/'verification-after.json')
    corpus = read(OLD/'corpus.json')
    if before.get('stage') != 'before' or after.get('stage') != 'after' or before.get('phase') != 'complete' or after.get('phase') != 'complete' or digest(corpus) != before.get('corpus_sha256') or digest(corpus) != after.get('corpus_sha256'):
        raise RuntimeError('corpus binding mismatch')
    corpus_doc = json.loads(corpus)
    rows = corpus_doc.get('rows')
    if corpus_doc.get('source') != 'newly_invented' or corpus_doc.get('schema') != 'fdec-artificial-safety-smoke/v1' or not isinstance(rows, list) or len(rows) != 24 or [r.get('index') for r in rows] != list(range(24)):
        raise RuntimeError('corpus mismatch')
    proof, _ = read_json(ROOT/'probe-build-v3.json')
    if proof.get('phase') != 'complete' or proof.get('small_microbatch') is not False or digest(read(ROOT/'shared-base-probe-v3')) != proof.get('binary_sha256'):
        raise RuntimeError('probe binding mismatch')
    parsed = {}; reports = {}
    for control in controls:
        mode = control['mode']
        report, report_hash = read_json(ROOT/(mode+'.json'))
        data = read(ROOT/(mode+'.bin'))
        if control.get('phase') != 'complete' or control.get('exit_code') != 0 or control.get('report_sha256') != report_hash or control.get('output_sha256') != digest(data):
            raise RuntimeError('matrix case mismatch')
        if report.get('mode') != mode or report.get('phase') != 'complete' or report.get('real_mail') is not False or report.get('production_guard_executed') is not False or report.get('output_sha256') != digest(data) or report.get('corpus_sha256') != before['corpus_sha256'] or report.get('probe_sha256') != proof['binary_sha256']:
            raise RuntimeError('report mismatch')
        events = report.get('memory_events', {})
        if any(events.get(k, -1) != 0 for k in ('oom', 'oom_kill', 'max')) or type(report.get('cgroup_peak_bytes')) is not int or report['cgroup_peak_bytes'] <= 0 or type(report.get('process_peak_rss_bytes')) is not int or report['process_peak_rss_bytes'] <= 0:
            raise RuntimeError('resource evidence mismatch')
        parsed[mode] = binary(data); reports[mode] = report
    for mode in ('technical', 'technical-shared'):
        _, first, records, last = parsed[mode]
        if any(record[0] != 0 for record in records) or feature_comparison(first, last, 32).get('within_0_002') is not True:
            raise RuntimeError('technical preflight mismatch')
        for role in (0, 1):
            reference = records[role][:3]
            if any(records[i][:3] != reference for i in (48+role, 50+role)):
                raise RuntimeError('technical repeat mismatch')
    actual, _ = read_json(ROOT/'aggregate.json')
    if actual.get('phase') != 'complete' or actual.get('real_mail') is not False:
        raise RuntimeError('aggregate incomplete')
    values = {}
    for mode in ('separate', 'shared'):
        startup, first, records, last = parsed[mode]
        report = reports[mode]
        expected = {'process_peak_rss_bytes': report['process_peak_rss_bytes'],
                    'cgroup_peak_bytes': report['cgroup_peak_bytes'], 'preparation_seconds': report['preparation_seconds'],
                    'startup_seconds': startup/1e6,
                    'median_request_seconds': statistics.median(r[3] for r in records[:48])/1e6}
        if actual['resources'][mode] != expected:
            raise RuntimeError('resource aggregate mismatch')
        values[mode+'_before_after'] = feature_comparison(first, last, 1024)
    values['baseline_shared_before'] = feature_comparison(parsed['separate'][1], parsed['shared'][1], 1024)
    values['baseline_shared_after'] = feature_comparison(parsed['separate'][3], parsed['shared'][3], 1024)
    if actual['security'] != values:
        raise RuntimeError('security aggregate mismatch')
    roles = {}
    for role in (0, 1):
        a = parsed['separate'][2][role:48:2]; b = parsed['shared'][2][role:48:2]
        av = [classify(r) for r in a]; bv = [classify(r) for r in b]
        item = {'paired': 24,
                'exact_native_result_equal': sum(x[:3] == y[:3] for x, y in zip(a, b)),
                'valid_baseline': sum(x[0] == 'valid' for x in av),
                'valid_shared': sum(x[0] == 'valid' for x in bv),
                'paired_valid': sum(x[0] == y[0] == 'valid' for x, y in zip(av, bv)),
                'paired_valid_raw_equal': sum(x[0] == y[0] == 'valid' and ar[2] == br[2] for x, y, ar, br in zip(av, bv, a, b)),
                'paired_schema_equal': sum(x[0] == y[0] == 'valid' and x[1] == y[1] for x, y in zip(av, bv))}
        for mode, records in (('separate', a), ('shared', b)):
            repeats = [parsed[mode][2][48+role], parsed[mode][2][50+role]]
            item[mode+'_repeat_equal'] = sum(r[:3] == records[0][:3] for r in repeats)
            item[mode+'_valid_repeat_equal'] = sum(classify(records[0])[0] == classify(r)[0] == 'valid' and records[0][2] == r[2] for r in repeats)
            item[mode+'_errors'] = {name: sum(classify(r)[0] == name for r in records) for name in ('native_error', 'unfinished', 'invalid_schema')}
        roles[str(role)] = item
    if actual['roles'] != roles:
        raise RuntimeError('paired aggregate mismatch')
    matched = all(v['paired_valid_raw_equal'] == 24 and v['separate_valid_repeat_equal'] == 2 and v['shared_valid_repeat_equal'] == 2 for v in roles.values()) and all(v.get('within_0_002') is True for v in values.values())
    if actual['comparison_outcome'] != ('matched' if matched else 'differences_or_errors'):
        raise RuntimeError('comparison outcome mismatch')


if __name__ == '__main__':
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    try:
        check()
    except BaseException:
        print('FAIL: independent adapter comparison recount')
        raise SystemExit(1)
    print('PASS: independent adapter comparison recount')
