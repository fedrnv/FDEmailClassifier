#!/usr/bin/env python3
"""Bind the private diagnostic wheel ledger to the completed build and files."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import types

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
WORK = ROOT / 'diagnostic-build-v1'
SCRIPTS = {'inspect_diagnostic_wheels.py': '3170fc6031b6a1cfdb053093b300aee0a22fdb3ddce99cf73473101a8a475438',
           'inspect_wheel.py': '6161321123d992b7f6d460540023018cd4376d9dbb41f217525d5fa0469d3dfe',
           'guard_check.py': '419ff316e9a52becb409a0df49a7185fe53a6cd656bea2b636844b7b62da2945'}


def main():
    if os.geteuid() != 0 or len(sys.argv) != 1:
        raise RuntimeError('invalid inspection pin request')
    def terminal():
        command = subprocess.run(['/usr/bin/systemctl', 'show', 'fdec315-diagnostic-build-v1.service',
                                  '-p', 'InvocationID', '-p', 'Result', '-p', 'ExecMainStatus',
                                  '-p', 'ExecMainCode', '-p', 'LoadState', '-p', 'ControlGroup',
                                  '-p', 'ActiveState', '-p', 'SubState'],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, text=True)
        values = dict(line.split('=', 1) for line in command.stdout.splitlines())
        if values != {'InvocationID': 'f78cffa6bd984ff2a5e9191ba16b077d', 'Result': 'success',
                      'ExecMainStatus': '0', 'ExecMainCode': '1', 'LoadState': 'loaded', 'ControlGroup': '',
                      'ActiveState': 'active', 'SubState': 'exited'}:
            raise RuntimeError('diagnostic build terminal differs')
        return values
    before_terminal = terminal()
    for name, expected in SCRIPTS.items():
        path = ROOT / name
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
                or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path):
            raise RuntimeError('invalid inspection helper')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd, 'rb') as stream:
            data = stream.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024 or hashlib.sha256(data).hexdigest() != expected:
            raise RuntimeError('inspection helper differs')
        module_name = name.removesuffix('.py')
        if module_name in sys.modules:
            raise RuntimeError('unexpected preloaded inspection helper')
        module = types.ModuleType(module_name)
        module.__file__ = str(path)
        exec(compile(data, str(path), 'exec'), module.__dict__)
        sys.modules[module_name] = module
    import guard_check
    import inspect_diagnostic_wheels as inspector
    import inspect_wheel
    guard = guard_check.private_read(inspector.GUARD).decode('ascii').splitlines()
    identities = {item for line in guard[1:] for item in line.split()[1:] if item != '-'}
    ledger_path = WORK / 'inspection-v1.json'
    ledger_bytes = guard_check.private_read(ledger_path)
    ledger = json.loads(ledger_bytes)
    if set(ledger) != {'default', 'private'}:
        raise RuntimeError('inspection ledger differs')
    manifest = guard_check.private_read(WORK / 'wheels.sha256')
    expected_lines = []
    for mode in ('default', 'private'):
        wheels = list((WORK / ('wheels-' + mode)).glob('*.whl'))
        if len(wheels) != 1 or inspector.inspect(wheels[0], mode, identities) != ledger[mode]:
            raise RuntimeError('diagnostic wheel differs')
        expected_lines.append(ledger[mode]['wheel_sha256'] + '  ' + str(wheels[0]))
        inspect_wheel.inspect_native_cache(WORK / ('target-' + mode))
    if manifest != ('\n'.join(expected_lines) + '\n').encode('ascii'):
        raise RuntimeError('build wheel manifest differs')
    if (guard_check.private_read(ledger_path) != ledger_bytes
            or guard_check.private_read(WORK / 'wheels.sha256') != manifest or terminal() != before_terminal):
        raise RuntimeError('inspection ledger changed')
    pin = hashlib.sha256(ledger_bytes).hexdigest().encode('ascii') + b'\n'
    fd = os.open(WORK / 'inspection-pin-v1.txt', os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(pin)
        stream.flush()
        os.fsync(stream.fileno())
    print('Private diagnostic inspection bound to completed build.')


if __name__ == '__main__':
    main()
