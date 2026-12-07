#!/usr/bin/env python3
"""Bind the reconciled build terminal without exposing private evidence.

This captures the already reconciled terminal, not a fresh input or artifact
attestation. The comparison worker must independently perform those checks.
"""
import fcntl
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path
import build_terminal_binding
import private_records
import protected_inputs

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
UNIT = build_terminal_binding.UNIT
PIN = ROOT / 'private-build-terminal-pin-v1.json'


def quiet():
    if os.path.lexists(PIN) or os.path.lexists(ROOT / (UNIT + '-intent.json')):
        raise RuntimeError('build pin exists or stage is unreconciled')
    if os.path.lexists(Path('/sys/fs/cgroup/system.slice') / (UNIT + '.service')):
        raise RuntimeError('build cgroup remains')
    fields = ('LoadState', 'ActiveState', 'SubState', 'ControlGroup')
    process = subprocess.run(['/usr/bin/systemctl', 'show', UNIT + '.service', '--no-pager',
                              *['--property=' + field for field in fields]],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, timeout=30, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8'})
    if process.returncode not in (0, 4):
        raise RuntimeError('build unit unavailable')
    values = {}
    for line in process.stdout.splitlines():
        key, separator, value = line.partition('=')
        if not separator or key in values:
            raise RuntimeError('invalid unit status')
        values[key] = value
    if (set(values) != set(fields) or values['LoadState'] not in ('loaded', 'not-found')
            or (values['ActiveState'], values['SubState'], values['ControlGroup']) != ('inactive', 'dead', '')):
        raise RuntimeError('build unit not quiescent')


def main():
    os.umask(0o077)
    if os.geteuid() != 0:
        raise RuntimeError('pin requires root')
    for path in (Path('/root'), ROOT, ROOT / 'private-build-v1'):
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
                or path.resolve(strict=True) != path):
            raise RuntimeError('invalid private directory')
    fd = os.open(ROOT / 'launcher.lock', os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'r+b') as lock:
        info = os.fstat(lock.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600:
            raise RuntimeError('invalid controller lock')
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        quiet()
        paths = (ROOT / (UNIT + '-gate.json'), ROOT / 'private-build-v1' / 'stage-completion.json',
                 ROOT / 'private-build-v1' / 'build.json', ROOT / (UNIT + '-terminal.json'))
        data = [protected_inputs.read_private(path) for path in paths]
        build = json.loads(data[2], object_pairs_hook=private_records.unique_object)
        if not isinstance(build, dict) or not isinstance(build.get('inputs'), dict):
            raise RuntimeError('invalid build inputs')
        terminal_sha = hashlib.sha256(data[3]).hexdigest()
        build_terminal_binding.verify(*data, build['inputs'], terminal_sha)
        if any(protected_inputs.read_private(path) != expected for path, expected in zip(paths, data)):
            raise RuntimeError('build records changed')
        quiet()
        record = {'schema': 'fdec313-private-build-pin/v1', 'manifest': build_terminal_binding.MANIFEST,
                  'terminal_sha256': terminal_sha}
        out = os.open(PIN, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(out, 'w', encoding='ascii') as file:
            json.dump(record, file, sort_keys=True, separators=(',', ':'))
            file.flush()
            os.fsync(file.fileno())
        directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    print('Private build terminal pinned.')


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        import sys
        print('Private build pin refused.', file=sys.stderr)
        raise SystemExit(1)
