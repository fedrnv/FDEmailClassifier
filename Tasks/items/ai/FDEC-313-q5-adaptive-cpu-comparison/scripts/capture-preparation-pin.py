#!/usr/bin/env python3
"""Pin the reconciled preparation proof without exposing its contents."""
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
UNIT = 'fdec313-private-prepare-v1'
MANIFEST = 'dc4c6de67763cd0849a62064f7405e2e5aac2dbf066832f52ffc67f0c888943b'
PIN = ROOT / 'private-preparation-terminal-pin-v1.json'


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeError('duplicate private field')
        result[key] = value
    return result


def read(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 2097152
            or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private record')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read(2097153)
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after) or len(data) != info.st_size:
        raise RuntimeError('private record changed')
    return data


def unit_quiescent(fields):
    return (set(fields) == {'LoadState', 'ActiveState', 'SubState', 'ControlGroup'}
            and fields['LoadState'] in ('loaded', 'not-found')
            and (fields['ActiveState'], fields['SubState']) == ('inactive', 'dead')
            and fields['ControlGroup'] == '')


def unit_status(unit, fields):
    result = subprocess.run(['/usr/bin/systemctl', 'show', unit + '.service', '--no-pager',
                             *['--property=' + field for field in fields]],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, timeout=30, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8'})
    if result.returncode not in (0, 4):
        raise RuntimeError('unit status unavailable')
    values = {}
    for line in result.stdout.splitlines():
        key, separator, value = line.partition('=')
        if not separator or key in values:
            raise RuntimeError('invalid unit status')
        values[key] = value
    return values


def ensure_quiescent():
    if os.path.lexists(PIN) or os.path.lexists(ROOT / (UNIT + '-intent.json')):
        raise RuntimeError('pin already exists or stage is unreconciled')
    cgroup = Path('/sys/fs/cgroup/system.slice') / (UNIT + '.service')
    if os.path.lexists(cgroup):
        raise RuntimeError('preparation cgroup still exists')
    fields = ('LoadState', 'ActiveState', 'SubState', 'ControlGroup')
    values = unit_status(UNIT, fields)
    if not unit_quiescent(values):
        raise RuntimeError('preparation unit is not quiescent')
    technical_unit = 'fdec313-technical-run-v2'
    expected = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                'ControlGroup': '', 'InvocationID': 'f8d1df784bf849bbb02146f6f6cddcca'}
    if unit_status(technical_unit, tuple(expected)) != expected:
        raise RuntimeError('technical positive unit identity differs')
    if os.path.lexists(Path('/sys/fs/cgroup/system.slice') / (technical_unit + '.service')):
        raise RuntimeError('technical positive cgroup still exists')


def capture():
    ensure_quiescent()
    gate_data = read(ROOT / (UNIT + '-gate.json'))
    receipt_data = read(ROOT / 'private-prepared-v1' / 'stage-completion.json')
    preparation_data = read(ROOT / 'private-prepared-v1' / 'preparation.json')
    terminal_data = read(ROOT / (UNIT + '-terminal.json'))
    technical_data = read(ROOT / 'technical-output.sha256')
    gate, receipt, terminal = (json.loads(data, object_pairs_hook=unique)
                               for data in (gate_data, receipt_data, terminal_data))
    if not all(isinstance(value, dict) for value in (gate, receipt, terminal)):
        raise RuntimeError('invalid preparation chain')
    nonce, invocation, pid = gate.get('nonce'), gate.get('invocation'), gate.get('pid')
    if (not isinstance(nonce, str) or re.fullmatch(r'[0-9a-f]{64}', nonce) is None
            or not isinstance(invocation, str) or re.fullmatch(r'[0-9a-f]{32}', invocation) is None
            or type(pid) is not int or not 1 < pid <= 4294967295):
        raise RuntimeError('invalid preparation identity')
    if gate != {'schema': 'fdec313-stage-gate/v1', 'unit': UNIT, 'pid': pid, 'nonce': nonce,
                'manifest': MANIFEST, 'invocation': invocation}:
        raise RuntimeError('preparation gate differs')
    preparation_sha = hashlib.sha256(preparation_data).hexdigest()
    if receipt != {'schema': 'fdec313-private-stage-completion/v1', 'phase': 'complete',
                   'unit': UNIT, 'pid': pid, 'nonce': nonce, 'manifest': MANIFEST,
                   'invocation': invocation, 'preparation_sha256': preparation_sha}:
        raise RuntimeError('preparation receipt differs')
    common = {'schema': 'fdec313-stage-terminal/v1', 'unit': UNIT, 'phase': 'complete',
              'manifest': MANIFEST, 'nonce': nonce, 'invocation': invocation,
              'artifact_sha256': hashlib.sha256(receipt_data).hexdigest(),
              'preparation_sha256': preparation_sha, 'gate_sha256': hashlib.sha256(gate_data).hexdigest()}
    if (set(terminal) != set(common) | {'terminal_state', 'cgroup_state'}
            or any(terminal.get(key) != value for key, value in common.items())
            or terminal['cgroup_state'] not in ('absent', 'empty')):
        raise RuntimeError('terminal proof differs')
    state = terminal['terminal_state']
    if (not isinstance(state, dict)
            or set(state) != {'LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode',
                              'ExecMainStatus', 'ControlGroup', 'InvocationID'}
            or (state['LoadState'], state['ActiveState'], state['SubState'], state['Result'],
                state['ExecMainCode'], state['ExecMainStatus']) != ('loaded', 'active', 'exited', 'success', '1', '0')
            or state['ControlGroup'] not in ('', '/system.slice/' + UNIT + '.service')
            or state['InvocationID'] != invocation):
        raise RuntimeError('terminal state differs')
    if any(read(path) != data for path, data in (
            (ROOT / (UNIT + '-gate.json'), gate_data),
            (ROOT / 'private-prepared-v1' / 'stage-completion.json', receipt_data),
            (ROOT / 'private-prepared-v1' / 'preparation.json', preparation_data),
            (ROOT / (UNIT + '-terminal.json'), terminal_data),
            (ROOT / 'technical-output.sha256', technical_data))):
        raise RuntimeError('preparation chain changed')
    pin = {'schema': 'fdec313-private-preparation-pin/v1', 'manifest': MANIFEST,
           'terminal_sha256': hashlib.sha256(terminal_data).hexdigest(),
           'technical_output_sha256': hashlib.sha256(technical_data).hexdigest()}
    ensure_quiescent()
    fd = os.open(PIN, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(pin, file, sort_keys=True, separators=(',', ':'))
        file.flush()
        os.fsync(file.fileno())
    directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    print('Private preparation proof pinned.')


def main():
    import fcntl
    os.umask(0o077)
    if os.geteuid() != 0:
        raise RuntimeError('pin requires root')
    for path in (Path('/root'), ROOT, ROOT / 'private-prepared-v1'):
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
                or path.resolve(strict=True) != path):
            raise RuntimeError('invalid private directory')
    fd = os.open(ROOT / 'launcher.lock', os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'r+b') as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600:
            raise RuntimeError('invalid controller lock')
        fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        capture()


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('Private preparation pin refused.', file=sys.stderr)
        raise SystemExit(1)
