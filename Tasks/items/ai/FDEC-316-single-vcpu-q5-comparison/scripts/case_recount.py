#!/usr/bin/env python3
"""Reconcile a finished private diagnostic case without printing its outputs."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import types

ROOT = Path('/root/fdec316-single-vcpu-q5-20261207')
ENV_ROOT = Path('/root/fdec315-selected-q5-python-20261207')
TRACE_SHA = 'f760b102bf8df70456e4c9c54801859b214b6223a1b83e6915949ab39bcf9437'
CASES = {'deny1': (1, 1), 'short5': (5, 24), 'short7': (7, 24), 'long7': (7, 1)}


def read(path, limit, private=True):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & (0o077 if private else 0o022) or path.resolve(strict=True) != path):
        raise ValueError('invalid protected case file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        data = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(opened) or identity(opened) != identity(after) or len(data) > limit:
        raise ValueError('protected case file changed')
    return data


def terminal(unit, invocation):
    keys = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus',
            'InvocationID', 'ControlGroup', 'MemoryPeak', 'CPUUsageNSec')
    command = ['/usr/bin/systemctl', 'show', unit]
    for key in keys:
        command.extend(('-p', key))
    output = subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout
    result = dict(line.split('=', 1) for line in output.splitlines())
    if (set(result) != set(keys) or result['LoadState'] != 'loaded' or result['ActiveState'] != 'active'
            or result['SubState'] != 'exited' or result['Result'] != 'success' or result['ExecMainCode'] != '1'
            or result['ExecMainStatus'] != '0' or result['InvocationID'] != invocation
            or result['ControlGroup'] != '' or not result['MemoryPeak'].isdigit()
            or not result['CPUUsageNSec'].isdigit()):
        raise RuntimeError('case did not complete successfully')
    group = Path('/sys/fs/cgroup/system.slice') / unit
    if group.exists():
        fields = dict(line.split() for line in (group / 'cgroup.events').read_text(encoding='ascii').splitlines())
        if fields.get('populated') != '0':
            raise RuntimeError('case cgroup still populated')
    return result


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate record field')
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError('non-finite record number')


def cpu_delta(before, after):
    required = ('usage_usec', 'user_usec', 'system_usec')
    optional = ('nr_periods', 'nr_throttled', 'throttled_usec')
    if not isinstance(before, dict) or not isinstance(after, dict):
        raise ValueError('missing CPU observations')
    if any((key in before) != (key in after) for key in optional):
        raise ValueError('CPU accounting fields changed')
    keys = required + tuple(key for key in optional if key in before)
    if any(type(before.get(key)) is not int or type(after.get(key)) is not int
           or before[key] < 0 or after[key] < before[key] for key in keys):
        raise ValueError('non-monotonic CPU accounting')
    return {key: after[key] - before[key] for key in keys}


def validate_stages(resource):
    names = ('before_preparation', 'before_requests', 'after_requests', 'after_verification')
    stages = [resource.get(name) for name in names]
    for stage in stages:
        if (not isinstance(stage, dict) or type(stage.get('memory_current_bytes')) is not int
                or stage['memory_current_bytes'] < 0 or not isinstance(stage.get('memory_stat_bytes'), dict)
                or any(type(stage['memory_stat_bytes'].get(key)) is not int or stage['memory_stat_bytes'][key] < 0
                       for key in ('anon', 'file', 'shmem'))):
            raise ValueError('invalid stage memory observation')
    cpu = [stage.get('cpu_totals_us') for stage in stages] + [resource.get('cpu_totals_us')]
    for first, second in zip(cpu, cpu[1:]):
        cpu_delta(first, second)
    if (resource.get('preparation_cpu_delta_us') != cpu_delta(cpu[0], cpu[1])
            or resource.get('requests_cpu_delta_us') != cpu_delta(cpu[1], cpu[2])):
        raise ValueError('CPU delta differs')


def check_empty_pycache(folder):
    cache = folder / 'empty-pycache'
    info = cache.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
            or cache.resolve(strict=True) != cache or sys.pycache_prefix != str(cache)
            or not sys.dont_write_bytecode or any(cache.iterdir())):
        raise RuntimeError('invalid bytecode isolation')


def parse_records(data, case, mask):
    denial = case == 'deny1'
    if case not in CASES or CASES[case][0] != mask:
        raise ValueError('invalid case scope')
    expected = CASES[case][1]
    if not data.endswith(b'\n'):
        raise ValueError('incomplete case records')
    rows = [json.loads(line, object_pairs_hook=unique, parse_constant=reject_constant)
            for line in data.decode('utf-8', errors='strict').splitlines()]
    if len(rows) != expected + 3 or any(not isinstance(row, dict) for row in rows):
        raise ValueError('case record count differs')
    start, resource, complete = rows[0], rows[-2], rows[-1]
    if (start.get('kind') != 'start' or start.get('mask') != mask or start.get('case') != case
            or start.get('expected') != expected or type(start.get('threads')) is not int or start['threads'] != 1
            or start.get('test_authority') is not True
            or complete != {'kind': 'complete', 'requests': expected} or resource.get('kind') != 'resource'):
        raise ValueError('case record boundary differs')
    for key in ('prepare_seconds', 'startup_seconds'):
        value = start.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError('invalid case timing')
    events, pressure = resource.get('memory_events'), resource.get('memory_pressure_totals_us')
    if (not isinstance(events, dict) or not isinstance(pressure, dict)
            or any(type(events.get(key)) is not int or events[key] < 0 for key in ('max', 'oom', 'oom_kill'))
            or events['oom'] or events['oom_kill'] or any(type(pressure.get(key)) is not int or pressure[key] < 0
                                                         for key in ('some', 'full'))
            or type(resource.get('memory_peak_bytes')) is not int or resource['memory_peak_bytes'] <= 0):
        raise ValueError('invalid case resource observations')
    validate_stages(resource)
    outcomes = {}
    for index, row in enumerate(rows[1:-2]):
        seconds = row.get('seconds')
        if (row.get('kind') != 'request' or type(row.get('index')) is not int or row['index'] != index
                or isinstance(seconds, bool) or not isinstance(seconds, (int, float))
                or not math.isfinite(seconds) or seconds < 0):
            raise ValueError('invalid case request record')
        outcome = row.get('outcome')
        if outcome != ('rejected_unattributed' if denial else 'valid'):
            raise ValueError('unexpected case outcome')
        outcomes[index] = outcome
        if not denial and not isinstance(row.get('result'), dict):
            raise ValueError('missing strict result')
    return rows, outcomes, resource


def main():
    if (os.geteuid() != 0 or sys.version_info[:2] != (3, 13) or sys.flags.isolated != 1
            or len(sys.argv) != 3 or sys.argv[1] not in CASES
            or re.fullmatch('[0-9a-f]{32}', sys.argv[2]) is None):
        raise RuntimeError('invalid recount invocation')
    case, invocation = sys.argv[1:]
    denial = case == 'deny1'
    mask, expected = CASES[case]
    unit = 'fdec316-case-' + case + '-v1.service'
    folder = ROOT / ('case-' + case + '-v1')
    check_empty_pycache(folder)
    before = terminal(unit, invocation)
    records = read(folder / 'records.jsonl', 2 * 1024 * 1024)
    trace = read(folder / 'trace.log', 16 * 1024 * 1024)
    code = read(ROOT / 'case-code-v1/trace_accounting.py', 1024 * 1024, private=False)
    if hashlib.sha256(code).hexdigest() != TRACE_SHA:
        raise RuntimeError('trace accounting differs')
    module = types.ModuleType('fdec315_trace_accounting')
    exec(compile(code, 'trace_accounting.py', 'exec'), module.__dict__)
    rows, outcomes, resource = parse_records(records, case, mask)
    if int(before['MemoryPeak']) < resource['memory_peak_bytes']:
        raise ValueError('terminal memory peak is inconsistent')
    parser_binding = None
    if not denial:
        bootstrap_path = ENV_ROOT / 'profile_bootstrap.py'
        bootstrap_code = read(bootstrap_path, 1024 * 1024, private=False)
        if hashlib.sha256(bootstrap_code).hexdigest() != '6c5cab83abb2c469ff7704d59a773ac2c7592dff97bba9358feee05c0f4aac2c':
            raise RuntimeError('parser bootstrap differs')
        bootstrap = types.ModuleType('fdec315_parser_bootstrap')
        exec(compile(bootstrap_code, str(bootstrap_path), 'exec'), bootstrap.__dict__)
        parser_binding = bootstrap.check_installed('private')
        if any(name == 'fdemailclassifier' or name.startswith('fdemailclassifier.') for name in sys.modules):
            raise RuntimeError('unexpected preloaded parser')
        import fdemailclassifier as fdec
        from fdemailclassifier import _native
        environment = ENV_ROOT / 'diag-env-private-v1'
        package = environment / 'lib/python3.13/site-packages/fdemailclassifier'
        native_files = list(package.glob('_native.*.so'))
        if (len(native_files) != 1 or Path(fdec.__file__).resolve() != package / '__init__.py'
                or Path(_native.__file__).resolve() != native_files[0]
                or hashlib.sha256(bootstrap.read(package / '__init__.py', 1024 * 1024)).hexdigest() != parser_binding['wrapper']
                or hashlib.sha256(bootstrap.read(native_files[0], 32 * 1024 * 1024)).hexdigest() != parser_binding['native']):
            raise RuntimeError('unexpected parser module')
        for row in rows[1:-2]:
            result = row['result']
            if fdec.parse_result(json.dumps(result, separators=(',', ':'))) != result:
                raise ValueError('strict result differs')
            security = result['security']
            if security['malware'] != 'unknown' or (not mask & 4 and
                    (security['spam'] != 'unknown' or security['phishing'] != 'unknown')):
                raise ValueError('security role boundary differs')
    summary = module.account(trace, mask, len(outcomes), outcomes, denial=denial)
    if denial and summary['guard_denials'] != 1:
        raise RuntimeError('guard denial not established')
    if (terminal(unit, invocation) != before or read(folder / 'records.jsonl', 2 * 1024 * 1024) != records
            or read(folder / 'trace.log', 16 * 1024 * 1024) != trace):
        raise RuntimeError('case changed during recount')
    if parser_binding is not None and bootstrap.check_installed('private') != parser_binding:
        raise RuntimeError('parser changed during recount')
    check_empty_pycache(folder)
    evidence = {'case': case, 'mask': mask, 'invocation': invocation, 'summary': summary,
                'resource': resource, 'terminal_memory_peak_bytes': int(before['MemoryPeak']),
                'terminal_cpu_usage_nsec': int(before['CPUUsageNSec']),
                'terminal_peak_above_limit': int(before['MemoryPeak']) > 3 * 1024**3,
                'records_sha256': hashlib.sha256(records).hexdigest(),
                'trace_sha256': hashlib.sha256(trace).hexdigest()}
    fd = os.open(folder / 'recount-v1.json', os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as stream:
        json.dump(evidence, stream, sort_keys=True, separators=(',', ':'))
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    if case == 'long7':
        print('Private long case reconciled; details remain private.')
    else:
        print('Private case reconciled:', case, 'full paths:', summary['full_paths'],
              'guard denials:', summary['guard_denials'], 'fallbacks:', summary['fallbacks'])


if __name__ == '__main__':
    main()
