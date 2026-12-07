#!/usr/bin/env python3
"""Pin all imports before running the standalone, synthetic isolation probe."""
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
CODE = ROOT / 'isolation-controls-code-v1'
NAMES = {'isolation_probe.py', 'private_prepare.py', 'protected_inputs.py', 'guard_tools.py', 'stage_gate.py'}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeError('duplicate field')
        result[key] = value
    return result


def read(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 2097152
            or path.resolve(strict=True) != path):
        raise RuntimeError('invalid file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read(2097153)
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after) or len(data) != info.st_size:
        raise RuntimeError('changed file')
    return data


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('isolated', 'shared-network'):
        raise RuntimeError('invalid request')
    mode, pin = sys.argv[1:]
    if re.fullmatch(r'[0-9a-f]{64}', pin) is None:
        raise RuntimeError('invalid pin')
    for directory in (Path('/root'), ROOT, CODE):
        info = directory.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
                or directory.resolve(strict=True) != directory):
            raise RuntimeError('invalid directory')
    manifest_data = read(CODE / 'code-manifest.json')
    if hashlib.sha256(manifest_data).hexdigest() != pin:
        raise RuntimeError('manifest mismatch')
    manifest = json.loads(manifest_data, object_pairs_hook=unique)
    if (not isinstance(manifest, dict) or set(manifest) != NAMES
            or {p.name for p in CODE.iterdir()} != NAMES | {'code-manifest.json'}):
        raise RuntimeError('inventory mismatch')
    for name in NAMES:
        if (not isinstance(manifest[name], str) or re.fullmatch(r'[0-9a-f]{64}', manifest[name]) is None
                or hashlib.sha256(read(CODE / name)).hexdigest() != manifest[name]):
            raise RuntimeError('source mismatch')
    sys.path.insert(0, str(CODE))
    import isolation_probe
    isolation_probe.main(mode)


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('Synthetic isolation control failed.', file=sys.stderr)
        raise SystemExit(1)
