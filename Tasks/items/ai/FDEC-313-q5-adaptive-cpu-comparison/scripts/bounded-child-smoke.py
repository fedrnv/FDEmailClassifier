#!/usr/bin/env python3
"""Exercise bounded-child lifecycle on synthetic processes only."""
import hashlib
import json
import os
import re
import signal
import stat
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
CODE = ROOT / 'bounded-child-smoke-input-v1'
WORK = ROOT / 'bounded-child-smoke-v1'


def private_directory(path):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
            or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private directory')


def read_module(expected):
    if re.fullmatch(r'[0-9a-f]{64}', expected) is None:
        raise RuntimeError('invalid module pin')
    path = CODE / 'bounded_child.py'
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid module file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read()
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after) or hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('module identity differs')
    module = types.ModuleType('fdec313_bounded_child_smoke')
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def main():
    if os.geteuid() != 0 or len(sys.argv) != 2:
        raise RuntimeError('invalid smoke request')
    for path in (Path('/root'), ROOT, CODE):
        private_directory(path)
    runner = read_module(sys.argv[1])
    WORK.mkdir(mode=0o700, exist_ok=False)
    private_directory(WORK)
    env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8'}
    commands = (
        ('success', 'import sys; print("synthetic success", flush=True)', 3.0, 0, b'synthetic success\n'),
        ('failure', 'import sys; print("synthetic failure", flush=True); sys.exit(7)', 3.0, 7, b'synthetic failure\n'),
        ('timeout', 'import time; print("synthetic partial", flush=True); time.sleep(10)', 0.5, -signal.SIGKILL, b'synthetic partial\n'),
    )
    for name, body, timeout, exitcode, expected_log in commands:
        log = WORK / (name + '.log')
        result = runner.run([sys.executable, '-I', '-B', '-c', body], env, WORK, log, timeout)
        if (result['outcome'] != name or result['returncode'] != exitcode
                or log.read_bytes() != expected_log or result['child_peak_rss_bytes'] <= 0
                or not 0 <= result['elapsed_seconds'] < 8):
            raise RuntimeError('synthetic child result differs')
    read_module(sys.argv[1])
    result = {'schema': 'fdec313-bounded-child-smoke/v1', 'phase': 'complete',
              'success': 1, 'failure': 1, 'timeout': 1}
    fd = os.open(WORK / 'summary.json', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(result, file, sort_keys=True, separators=(',', ':'))
        file.flush()
        os.fsync(file.fileno())
    directory = os.open(WORK, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('Bounded child smoke failed.', file=sys.stderr)
        raise SystemExit(1)
