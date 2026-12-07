#!/usr/bin/env python3
"""Check selected private role tuples without displaying their identities."""
import json
import os
from pathlib import Path
import re
import stat
import sys


def private_read(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path):
        raise ValueError('invalid private input')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        data = stream.read(1024 * 1024 + 1)
        after = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(opened) or identity(opened) != identity(after) or len(data) > 1024 * 1024:
        raise ValueError('private input changed or is too large')
    return data


def validate(guard, manifest, metadata):
    if not isinstance(metadata, dict) or set(metadata) != {'q5_sha256', 'q5_size'}:
        raise ValueError('invalid metadata')
    def digest(value):
        if not isinstance(value, str) or re.fullmatch('[0-9a-f]{64}', value) is None or value == '0' * 64:
            raise ValueError('invalid identity')
        return value
    base = digest(metadata['q5_sha256'])
    if type(metadata['q5_size']) is not int or metadata['q5_size'] <= 0:
        raise ValueError('invalid derivative size')
    files = manifest.get('files') if isinstance(manifest, dict) else None
    if not isinstance(files, list):
        raise ValueError('invalid manifest')
    def adapter(name):
        entries = [item for item in files if isinstance(item, dict) and item.get('path') == name]
        if len(entries) != 1:
            raise ValueError('ambiguous adapter')
        return digest(entries[0].get('sha256'))
    a = adapter('providers/833_step650/adapter-f16.gguf')
    b = adapter('providers/1234_step960/adapter-f16.gguf')
    if a == b:
        raise ValueError('duplicate adapters')
    expected = {f'general-833 {base} {a}', f'general-1234 {base} {b}', f'security {base} -'}
    lines = guard.decode('ascii').splitlines()
    if len(lines) != 4 or lines[0] != 'fdec-private-shared-guard/v1' or set(lines[1:]) != expected:
        raise ValueError('guard tuples differ')


def main():
    if len(sys.argv) != 1 or os.geteuid() != 0:
        raise RuntimeError('invalid invocation')
    root = Path('/root/fdec295-q5-worker-20261206')
    validate(private_read(root / 'guard-list.txt'),
             json.loads(private_read(root / 'selected/manifest.bin')),
             json.loads(private_read(root / 'selected/metadata.json')))
    print('Selected guard has exactly the three expected role tuples.')


if __name__ == '__main__':
    main()
