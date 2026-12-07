#!/usr/bin/env python3
"""Compare a reconciled role subset to the protected full-profile results."""
import json
import math
import os
from pathlib import Path
import statistics
import stat
import sys
import types

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
SUPERVISOR_SHA = '64f1f2d5d0800ea12470f6681e5af80a4d2f7e49134154ab8702cc785247daa8'
FULL_INVOCATION = '73d2d6cc6524478a98aa5856c2843262'
FIELDS = ('spam', 'phishing', 'malware')


def summarize(full_rows, partial_rows, mask):
    def select(rows):
        values = [row for row in rows if isinstance(row, dict) and row.get('kind') == 'request']
        if (len(values) != 24 or any(type(row.get('index')) is not int or row['index'] != index
                or row.get('outcome') != 'valid' or not isinstance(row.get('result'), dict)
                for index, row in enumerate(values))):
            raise ValueError('incomplete paired request records')
        for row in values:
            security = row['result'].get('security')
            if (not isinstance(security, dict) or set(security) != set(FIELDS)
                    or any(security[field] not in ('unknown', 'clear', 'flagged') for field in FIELDS)):
                raise ValueError('invalid security fields')
        return values
    if type(mask) is not int or mask not in range(1, 7):
        raise ValueError('invalid partial role mask')
    full, partial = select(full_rows), select(partial_rows)
    if any(row['result']['security']['malware'] != 'unknown' for row in full + partial):
        raise ValueError('unsupported malware assessment')
    times = [row.get('seconds') for row in partial]
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in times):
        raise ValueError('invalid request time')
    if not mask & 4 and any(row['result']['security'][field] != 'unknown'
                            for row in partial for field in FIELDS):
        raise ValueError('omitted security role produced a security assessment')
    without_security = lambda result: {key: value for key, value in result.items() if key != 'security'}
    return {'pairs': 24, 'mask': mask,
            'identical_results': sum(a['result'] == b['result'] for a, b in zip(full, partial)),
            'identical_nonsecurity': sum(without_security(a['result']) == without_security(b['result'])
                                        for a, b in zip(full, partial)),
            'security_availability': {'spam': 'selected' if mask & 4 else 'omitted',
                                      'phishing': 'selected' if mask & 4 else 'omitted',
                                      'malware': 'unsupported'},
            'security_wire_equal': {field: sum(a['result']['security'][field] == b['result']['security'][field]
                                               for a, b in zip(full, partial)) for field in FIELDS},
            'partial_security_counts': {field: {state: sum(row['result']['security'][field] == state for row in partial)
                                               for state in ('unknown', 'clear', 'flagged')} for field in FIELDS},
            'partial_median_seconds': statistics.median(times)}


def main():
    if (os.geteuid() != 0 or sys.flags.isolated != 1 or not sys.dont_write_bytecode
            or len(sys.argv) != 2 or sys.argv[1] not in tuple(str(i) for i in range(1, 7))):
        raise RuntimeError('invalid partial comparison')
    import hashlib
    supervisor_path = ROOT / 'case_supervisor.py'
    info = supervisor_path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o022 or supervisor_path.resolve(strict=True) != supervisor_path):
        raise RuntimeError('invalid supervisor path')
    fd = os.open(supervisor_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        code = stream.read(1024 * 1024 + 1)
        after = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if (identity(info) != identity(opened) or identity(opened) != identity(after)
            or len(code) > 1024 * 1024 or hashlib.sha256(code).hexdigest() != SUPERVISOR_SHA):
        raise RuntimeError('supervisor differs')
    supervisor = types.ModuleType('fdec315_verified_supervisor')
    exec(compile(code, str(supervisor_path), 'exec'), supervisor.__dict__)
    case = sys.argv[1]
    supervisor.verify_completed(case)
    full = ROOT / 'case-7-v1'
    partial = ROOT / ('case-' + case + '-v1')
    paths = {'full_count': full / 'recount-v1.json', 'full_records': full / 'records.jsonl',
             'full_trace': full / 'trace.log', 'partial_count': partial / 'recount-v1.json',
             'partial_records': partial / 'records.jsonl', 'partial_trace': partial / 'trace.log'}
    data = {key: supervisor.read(path, 16 * 1024 * 1024) for key, path in paths.items()}
    for prefix, invocation, mask in (('full', FULL_INVOCATION, 7),
                                      ('partial', json.loads(data['partial_count'])['invocation'], int(case))):
        evidence = json.loads(data[prefix + '_count'])
        if (evidence.get('mask') != mask or evidence.get('invocation') != invocation
                or evidence.get('records_sha256') != supervisor.sha(data[prefix + '_records'])
                or evidence.get('trace_sha256') != supervisor.sha(data[prefix + '_trace'])
                or evidence.get('summary', {}).get('inputs') != 24):
            raise RuntimeError('case evidence differs')
    full_status = supervisor.service('fdec315-case-7-v1.service')
    if any(full_status.get(key) != value for key, value in
           {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited', 'Result': 'success',
            'ExecMainCode': '1', 'ExecMainStatus': '0', 'InvocationID': FULL_INVOCATION, 'ControlGroup': ''}.items()):
        raise RuntimeError('full-profile terminal differs')
    full_rows = [json.loads(line) for line in data['full_records'].splitlines()]
    partial_rows = [json.loads(line) for line in data['partial_records'].splitlines()]
    summary = summarize(full_rows, partial_rows, int(case))
    if any(supervisor.read(path, 16 * 1024 * 1024) != data[key] for key, path in paths.items()):
        raise RuntimeError('case evidence changed')
    supervisor.verify_completed(case)
    supervisor.save(partial / 'paired-summary-v1.json', supervisor.canonical(summary))
    print('Partial profile aggregate:', summary)


if __name__ == '__main__':
    main()
