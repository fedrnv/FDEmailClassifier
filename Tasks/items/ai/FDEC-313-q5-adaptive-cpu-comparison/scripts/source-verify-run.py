#!/usr/bin/env python3
"""Read-only verification of the private diagnostic source tree."""
import hashlib
import json
import os
import re
import stat
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
VERIFIER = ROOT / 'source-verify-v1.py'
SUMMARY = ROOT / 'source-verify-v1.json'


def load(expected):
    if re.fullmatch(r'[0-9a-f]{64}', expected) is None:
        raise RuntimeError('invalid verifier pin')
    for path in (Path('/root'), ROOT, ROOT / 'source'):
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
                or path.resolve(strict=True) != path):
            raise RuntimeError('invalid root')
    info = VERIFIER.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600 or VERIFIER.resolve(strict=True) != VERIFIER):
        raise RuntimeError('invalid verifier')
    fd = os.open(VERIFIER, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read()
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after) or hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('verifier identity differs')
    module = types.ModuleType('fdec313_source_identity')
    module.__file__ = str(VERIFIER)
    exec(compile(data, str(VERIFIER), 'exec'), module.__dict__)
    return module


def main():
    if os.geteuid() != 0 or len(sys.argv) != 2 or os.path.lexists(SUMMARY):
        raise RuntimeError('invalid verification request')
    verifier = load(sys.argv[1])
    result = verifier.verify_candidate(ROOT / 'fdec313-base.tar', ROOT / 'fdec313-overlay-v2.tar', ROOT / 'source')
    load(sys.argv[1])
    data = {'schema': 'fdec313-diagnostic-source-verification/v1', 'phase': 'complete', **result}
    fd = os.open(SUMMARY, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(data, file, sort_keys=True, separators=(',', ':'))
        file.flush()
        os.fsync(file.fileno())
    print('Diagnostic source verified.')


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('Diagnostic source verification failed.', file=sys.stderr)
        raise SystemExit(1)
