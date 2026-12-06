#!/usr/bin/env python3
"""Validate complete private records and report aggregates, never examples."""
import hashlib
import json
import math
import os
import resource
import stat
import statistics
import struct
import sys
from pathlib import Path

ROOT = Path('/root/fdec283-adapter-20261206')
PACKAGE = Path('/root/fdec279-private-v3-20261205/pkg-private')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def parse_binary(data):
    if not data.startswith(b'FDLORA1\0') or len(data) < 16:
        raise RuntimeError('invalid result marker')
    offset = 8
    def unpack(fmt):
        nonlocal offset
        size = struct.calcsize(fmt)
        if offset + size > len(data):
            raise RuntimeError('truncated result')
        values = struct.unpack_from(fmt, data, offset)
        offset += size
        return values
    def security(expected_phase):
        phase, code, count = unpack('<IiI')
        if phase != expected_phase or count > 4096 or (code != 0 and count):
            raise RuntimeError('invalid security record')
        values = unpack('<' + str(count) + 'f')
        if any(not math.isfinite(x) for x in values):
            raise RuntimeError('nonfinite security value')
        return code, values
    startup, = unpack('<Q')
    first = security(0)
    records = []
    expected = [(i, role, 0) for i in range(24) for role in (0, 1)] + [(0, role, 1) for role in (0, 1, 0, 1)]
    for wanted in expected:
        sample, role, iteration, code, ended, length, micros = unpack('<IIIiIIQ')
        if (sample, role, iteration) != wanted or ended not in (0, 1) or length > 16384 or offset + length > len(data):
            raise RuntimeError('invalid generation record')
        raw = data[offset:offset+length]
        offset += length
        records.append({'role': role, 'sample': sample, 'iteration': iteration,
                        'code': code, 'ended': ended, 'raw': raw, 'micros': micros})
    last = security(1)
    if offset != len(data):
        raise RuntimeError('unexpected trailing bytes')
    return {'startup_us': startup, 'first': first, 'last': last, 'records': records}


def security_diff(left, right, dimensions=None):
    ca, a = left; cb, b = right
    if ca != 0 or cb != 0 or not a or len(a) != len(b) or (dimensions is not None and len(a) != dimensions):
        return {'comparable': False, 'codes': [ca, cb], 'lengths': [len(a), len(b)]}
    maximum = max(abs(x-y) for x, y in zip(a, b))
    return {'comparable': True, 'dimensions': len(a), 'max_abs_difference': maximum,
            'within_0_002': maximum < 0.002}


def parse_schema(fdec, record):
    if record['code'] != 0:
        return 'native_error', None
    if record['ended'] != 1:
        return 'unfinished', None
    try:
        return 'valid', fdec.parse_result(record['raw'].decode('utf-8', errors='strict'))
    except (UnicodeError, ValueError):
        return 'invalid_schema', None


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if os.geteuid() != 0 or sys.version_info[:2] != (3, 13) or len(sys.argv) != 1:
        raise RuntimeError('private aggregate required')
    module = PACKAGE/'fdemailclassifier'
    for path in (Path('/root'), ROOT, PACKAGE.parent, PACKAGE, module):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid private parser directory')
    if os.path.lexists(module/'__pycache__'):
        raise RuntimeError('unexpected parser bytecode cache')
    extension = module/'_native.so'; wrapper = module/'__init__.py'
    for path in (extension, wrapper, PACKAGE.parent/'private.sha256'):
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
            raise RuntimeError('invalid private parser file')
    if sha(extension) != (PACKAGE.parent/'private.sha256').read_text(encoding='ascii').strip():
        raise RuntimeError('strict parser native identity mismatch')
    if hashlib.sha256(wrapper.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != 'f9ce121a4499f6d039333d761c428a3a52c40c6a999af0e8e9bc7bf9fec319ab':
        raise RuntimeError('strict parser wrapper mismatch')
    sys.path.insert(0, str(PACKAGE))
    import fdemailclassifier as fdec
    if Path(fdec.__file__).resolve() != wrapper or Path(fdec._native.__file__).resolve() != extension:
        raise RuntimeError('unexpected parser')
    matrix = json.loads((ROOT/'matrix.json').read_bytes())
    harness = matrix.get('harness_sha256')
    if not isinstance(harness, dict) or set(harness) != {'run_case.py', 'aggregate.py', 'build_probe.py', 'clean_gguf.py', 'unit_state.py'} or any(sha(ROOT/name) != digest for name, digest in harness.items()):
        raise RuntimeError('matrix harness binding mismatch')
    controls = matrix.get('cases')
    if matrix.get('phase') != 'complete' or matrix.get('real_mail') is not False or not isinstance(controls, list) or [c.get('mode') for c in controls] != ['technical', 'technical-shared', 'separate', 'shared']:
        raise RuntimeError('matrix incomplete')
    for control in controls:
        mode = control['mode']; report = ROOT/(mode+'.json'); data = ROOT/(mode+'.bin')
        if control.get('phase') != 'complete' or control.get('exit_code') != 0 or control.get('report_sha256') != sha(report) or control.get('output_sha256') != sha(data):
            raise RuntimeError('matrix case binding mismatch')
    cases = {}
    for mode in ('separate', 'shared'):
        report = json.loads((ROOT/(mode+'.json')).read_bytes())
        data = ROOT/(mode+'.bin')
        if report.get('mode') != mode or report.get('phase') != 'complete' or report.get('real_mail') is not False or report.get('production_guard_executed') is not False or report.get('output_sha256') != sha(data):
            raise RuntimeError('case report mismatch')
        events = report.get('memory_events', {})
        if any(events.get(k, -1) != 0 for k in ('oom', 'oom_kill', 'max')) or report.get('cgroup_peak_bytes', 0) <= 0 or report.get('process_peak_rss_bytes', 0) <= 0:
            raise RuntimeError('resource evidence unavailable')
        cases[mode] = (report, parse_binary(data.read_bytes()))
    baseline, candidate = cases['separate'], cases['shared']
    if baseline[0]['corpus_sha256'] != candidate[0]['corpus_sha256'] or baseline[0]['probe_sha256'] != candidate[0]['probe_sha256']:
        raise RuntimeError('unpaired cases')
    result = {'phase': 'complete', 'real_mail': False, 'roles': {}, 'resources': {}, 'security': {}}
    for mode, (report, parsed) in cases.items():
        result['resources'][mode] = {'process_peak_rss_bytes': report['process_peak_rss_bytes'],
            'cgroup_peak_bytes': report['cgroup_peak_bytes'], 'preparation_seconds': report['preparation_seconds'],
            'startup_seconds': parsed['startup_us']/1e6,
            'median_request_seconds': statistics.median(r['micros'] for r in parsed['records'][:48])/1e6}
        result['security'][mode+'_before_after'] = security_diff(parsed['first'], parsed['last'], 1024)
    result['security']['baseline_shared_before'] = security_diff(baseline[1]['first'], candidate[1]['first'], 1024)
    result['security']['baseline_shared_after'] = security_diff(baseline[1]['last'], candidate[1]['last'], 1024)
    for role in (0, 1):
        a = [r for r in baseline[1]['records'][:48] if r['role'] == role]
        b = [r for r in candidate[1]['records'][:48] if r['role'] == role]
        if len(a) != 24 or len(b) != 24:
            raise RuntimeError('missing role outputs')
        av = [parse_schema(fdec, r) for r in a]; bv = [parse_schema(fdec, r) for r in b]
        item = {'paired': 24, 'exact_native_result_equal': sum((x['code'], x['ended'], x['raw']) == (y['code'], y['ended'], y['raw']) for x, y in zip(a, b)),
                'valid_baseline': sum(reason == 'valid' for reason, _ in av),
                'valid_shared': sum(reason == 'valid' for reason, _ in bv),
                'paired_valid': sum(x[0] == y[0] == 'valid' for x, y in zip(av, bv)),
                'paired_valid_raw_equal': sum(x[0] == y[0] == 'valid' and ar['raw'] == br['raw'] for x, y, ar, br in zip(av, bv, a, b)),
                'paired_schema_equal': sum(x[0] == y[0] == 'valid' and x[1] == y[1] for x, y in zip(av, bv))}
        for mode, (_, parsed) in cases.items():
            base = parsed['records'][role]
            repeated = [r for r in parsed['records'][48:] if r['role'] == role]
            if len(repeated) != 2:
                raise RuntimeError('missing adapter-order checks')
            item[mode+'_repeat_equal'] = sum((r['code'], r['ended'], r['raw']) == (base['code'], base['ended'], base['raw']) for r in repeated)
            item[mode+'_valid_repeat_equal'] = sum(parse_schema(fdec, base)[0] == parse_schema(fdec, r)[0] == 'valid' and base['raw'] == r['raw'] for r in repeated)
            role_records = a if mode == 'separate' else b
            item[mode+'_errors'] = {name: sum(parse_schema(fdec, r)[0] == name for r in role_records)
                                    for name in ('native_error', 'unfinished', 'invalid_schema')}
        result['roles'][str(role)] = item
    result['comparison_outcome'] = ('matched' if all(
        value['paired_valid_raw_equal'] == 24 and value['separate_valid_repeat_equal'] == 2 and value['shared_valid_repeat_equal'] == 2
        for value in result['roles'].values()) and all(
        item.get('within_0_002') is True for item in result['security'].values()) else 'differences_or_errors')
    target = ROOT/'aggregate.json'
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as f:
        json.dump(result, f, sort_keys=True)
    print('Private aggregate verified and saved.')


if __name__ == '__main__':
    main()
