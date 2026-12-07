#!/usr/bin/env python3
"""Apply two pinned trace-only transformations to a new private source copy."""
import hashlib
import os
from pathlib import Path
import stat
import diagnostic_overlay
import source_check

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
ARCHIVE_SHA = 'b2878feedfa34cc0ad2e80063f93b6529bee186b92f79c7064c51234a5303206'
SHARED = 'crates/core/src/runtime/selected/shared.rs'
NATIVE = 'crates/core/src/inference/native.rs'
EXPECTED = {SHARED: 'ccb4415755c73488388c72d10d7a1f9151fbbda122666fce1b2b892026561ae9',
            NATIVE: 'adacbc19f03af7430c3b544ba59bd7083436178f54004cbd11e3d42838c9734a'}


def main():
    tree = ROOT / 'diagnostic-source-v1'
    for path in (ROOT, tree):
        info = path.lstat()
        if (os.geteuid() != 0 or not stat.S_ISDIR(info.st_mode) or info.st_uid != 0
                or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path):
            raise RuntimeError('invalid private source directory')
    archive = ROOT / 'public-source-92c0a29.tar'
    source_check.verify(archive, tree, ARCHIVE_SHA)
    transformed = {SHARED: diagnostic_overlay.shared((tree / SHARED).read_bytes()),
                   NATIVE: diagnostic_overlay.native((tree / NATIVE).read_bytes())}
    if any(hashlib.sha256(data).hexdigest() != EXPECTED[path] for path, data in transformed.items()):
        raise RuntimeError('unexpected transformed source')
    for relative, data in transformed.items():
        fd = os.open(tree / relative, os.O_WRONLY | os.O_TRUNC | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    result = source_check.verify(archive, tree, ARCHIVE_SHA, EXPECTED)
    print('Private diagnostic source checked:', *result)


if __name__ == '__main__':
    main()
