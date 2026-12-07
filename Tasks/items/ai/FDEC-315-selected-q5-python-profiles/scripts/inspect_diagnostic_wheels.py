#!/usr/bin/env python3
"""Inspect two private diagnostic wheels without revealing protected identities."""
import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
WORK = ROOT / 'diagnostic-build-v1'
GUARD = Path('/root/fdec295-q5-worker-20261206/guard-list.txt')
TRACE = (b'FDEC315 phase=first', b'FDEC315 native=guard-enter', b'FDEC315 native=generate-enter',
         b'FDEC315 native=security-enter', b'FDEC315 guard=denied')
SYNTHETIC = (b'_synthetic_self_test', b'_synthetic_selected_classifier', b'_synthetic_bound_classifier')


def inspect(path, mode, identities):
    if mode not in ('default', 'private') or not path.name.endswith('-cp313-cp313-linux_x86_64.whl'):
        raise ValueError('invalid diagnostic wheel')
    if not isinstance(identities, set) or len(identities) != 3:
        raise ValueError('invalid selected identity set')
    payload = path.read_bytes()
    with zipfile.ZipFile(path) as wheel:
        names = wheel.namelist()
        extensions = [name for name in names if name.startswith('fdemailclassifier/_native.') and name.endswith('.so')]
        if (wheel.testzip() is not None or len(names) != len(set(names)) or len(extensions) != 1
                or 'fdemailclassifier/py.typed' not in names):
            raise ValueError('unexpected wheel contents')
        native = wheel.read(extensions[0])
    if any(marker not in native for marker in TRACE) or any(marker in native for marker in SYNTHETIC):
        raise ValueError('unexpected diagnostic feature markers')
    count = sum(identity.encode('ascii') in native for identity in identities)
    if (mode == 'default' and count != 0) or (mode == 'private' and count != len(identities)):
        raise ValueError('unexpected selected guard identity presence')
    return {'wheel_sha256': hashlib.sha256(payload).hexdigest(),
            'extension_sha256': hashlib.sha256(native).hexdigest(), 'extension_path': extensions[0]}


def main():
    if os.geteuid() != 0 or len(sys.argv) != 1:
        raise RuntimeError('invalid diagnostic inspection')
    sys.path.insert(0, str(ROOT))
    import guard_check
    import inspect_wheel
    guard = guard_check.private_read(GUARD).decode('ascii').splitlines()
    if len(guard) != 4 or guard[0] != 'fdec-private-shared-guard/v1':
        raise RuntimeError('invalid selected guard')
    identities = {part for line in guard[1:] for part in line.split()[1:] if part != '-'}
    result = {}
    for mode in ('default', 'private'):
        paths = list((WORK / ('wheels-' + mode)).glob('*.whl'))
        if len(paths) != 1:
            raise RuntimeError('ambiguous diagnostic wheel')
        result[mode] = inspect(paths[0], mode, identities)
        inspect_wheel.inspect_native_cache(WORK / ('target-' + mode))
    fd = os.open(WORK / 'inspection-v1.json', os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as stream:
        json.dump(result, stream, sort_keys=True, separators=(',', ':'))
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    print('Both diagnostic wheel contents and CPU settings inspected.')


if __name__ == '__main__':
    main()
