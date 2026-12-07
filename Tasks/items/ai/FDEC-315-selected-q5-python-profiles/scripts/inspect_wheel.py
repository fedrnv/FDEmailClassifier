#!/usr/bin/env python3
"""Inspect the private wheel without printing its embedded private identities."""
import hashlib
import json
import os
from pathlib import Path
import zipfile

import guard_check

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
WORK = ROOT / 'private-build-v1'
GUARD = Path('/root/fdec295-q5-worker-20261206/guard-list.txt')


def inspect_wheel(path, guard):
    if not path.name.endswith('-cp313-cp313-linux_x86_64.whl'):
        raise ValueError('unexpected wheel tag')
    payload = path.read_bytes()
    with zipfile.ZipFile(path) as wheel:
        if wheel.testzip() is not None:
            raise ValueError('damaged wheel')
        names = wheel.namelist()
        if len(set(names)) != len(names):
            raise ValueError('duplicate wheel path')
        extensions = [name for name in names if name.startswith('fdemailclassifier/_native.') and name.endswith('.so')]
        if len(extensions) != 1 or 'fdemailclassifier/py.typed' not in names:
            raise ValueError('unexpected wheel contents')
        extension = wheel.read(extensions[0])
    lines = guard.decode('ascii').splitlines()
    if len(lines) != 4 or lines[0] != 'fdec-private-shared-guard/v1':
        raise ValueError('invalid guard')
    identities = {part for line in lines[1:] for part in line.split()[1:] if part != '-'}
    if len(identities) != 3 or any(identity.encode('ascii') not in extension for identity in identities):
        raise ValueError('private guard identities absent from extension')
    if any(name in extension for name in (b'_synthetic_self_test', b'_synthetic_selected_classifier',
                                           b'_synthetic_bound_classifier')):
        raise ValueError('synthetic Python fixture is present')
    return {'wheel_sha256': hashlib.sha256(payload).hexdigest(),
            'extension_sha256': hashlib.sha256(extension).hexdigest(), 'extension_path': extensions[0]}


def inspect_native_cache(target):
    matches = list((target / 'release/build').glob('fdemailclassifier-core-*/out/fdec-native-build/CMakeCache.txt'))
    if len(matches) != 1:
        raise ValueError('ambiguous native configuration')
    cache = matches[0].read_text(encoding='utf-8')
    expected = {'FDEC_AVX2': 'ON', 'FDEC_SHARED_LORA': 'ON', 'FDEC_SMALL_CPU_UBATCH': 'ON',
                'FDEC_SHARED_TEST_COUNTERS': 'OFF', 'FDEC_CPU_Q8_KV_CACHE': 'OFF',
                'GGML_CUDA': 'OFF', 'GGML_METAL': 'OFF', 'GGML_VULKAN': 'OFF'}
    if any(cache.count(name + ':BOOL=' + value + '\n') != 1 for name, value in expected.items()):
        raise ValueError('unexpected native configuration')


def main():
    if os.geteuid() != 0:
        raise RuntimeError('invalid inspection invocation')
    paths = list((WORK / 'wheels').glob('*.whl'))
    if len(paths) != 1:
        raise RuntimeError('ambiguous private wheel')
    guard = guard_check.private_read(GUARD)
    result = inspect_wheel(paths[0], guard)
    inspect_native_cache(WORK / 'target')
    output = WORK / 'inspection-v1.json'
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as stream:
        json.dump(result, stream, sort_keys=True, separators=(',', ':'))
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    print('Private wheel contents and native build settings inspected.')


if __name__ == '__main__':
    main()
