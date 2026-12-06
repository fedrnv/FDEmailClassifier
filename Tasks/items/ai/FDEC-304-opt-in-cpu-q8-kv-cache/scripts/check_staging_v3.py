#!/usr/bin/env python3
"""Verify the protected Git archive and exact task-scoped source overlay."""
import hashlib
import json
import os
import stat
import tarfile
from pathlib import Path

ROOT = Path('/root/fdec304-q8kv-v3-20261206')
ARCHIVE_SHA = '0a7de35be68ce1d9f368615a6e3f444b0ef9940c1ab1c17edddf32b280e71ab3'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    expected = os.environ.get('FDEC304_OVERLAYS_SHA','')
    archive = (ROOT/'source.tar').read_bytes()
    overlay_bytes = (ROOT/'source-overlays-v2.json').read_bytes()
    if len(expected) != 64 or sha(archive) != ARCHIVE_SHA or sha(overlay_bytes) != expected:
        raise RuntimeError('source evidence mismatch')
    overlays = json.loads(overlay_bytes)
    source = ROOT/'source'; seen = set()
    with tarfile.open(ROOT/'source.tar','r:') as tar:
        for item in tar:
            path = Path(item.name); name = path.as_posix().rstrip('/')
            if (path.is_absolute() or '..' in path.parts or name in seen
                    or not (item.isfile() or item.isdir())):
                raise RuntimeError('invalid source archive')
            seen.add(name)
            file = source/path; info = file.lstat()
            if info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
                raise RuntimeError('source permissions invalid')
            if item.isdir():
                if not stat.S_ISDIR(info.st_mode): raise RuntimeError('source directory changed')
            else:
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1: raise RuntimeError('source file invalid')
                expected_sha = overlays.get(name)
                if expected_sha is None:
                    expected_sha = sha(tar.extractfile(item).read())
                if sha(file.read_bytes()) != expected_sha: raise RuntimeError('source file changed')
    if set(overlays)-seen:
        raise RuntimeError('overlay path absent from archive')
    for path in source.rglob('*'):
        if path.relative_to(source).as_posix() not in seen:
            raise RuntimeError('unexpected source entry')
    print('Protected source identity verified')


if __name__ == '__main__':
    main()
