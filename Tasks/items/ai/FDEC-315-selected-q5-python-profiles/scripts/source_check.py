#!/usr/bin/env python3
"""Check every file and directory of the public source archive against a tree."""
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile


def sha(stream):
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        result.update(block)
    return result.hexdigest()


def verify(archive_path, source, expected_sha, overrides=None):
    archive_path, source = Path(archive_path), Path(source)
    if source.resolve(strict=True) != source or not stat.S_ISDIR(source.lstat().st_mode):
        raise ValueError('invalid source root')
    info = archive_path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or archive_path.resolve(strict=True) != archive_path:
        raise ValueError('invalid archive')
    fd = os.open(archive_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        if (info.st_dev, info.st_ino, info.st_size) != (before.st_dev, before.st_ino, before.st_size) or sha(stream) != expected_sha:
            raise ValueError('archive identity mismatch')
        stream.seek(0)
        files, directories, names = {}, set(), set()
        with tarfile.open(fileobj=stream, mode='r:*') as archive:
            for item in archive:
                path = PurePosixPath(item.name)
                name = str(path)
                if (not item.name or '\\' in item.name or path.is_absolute()
                        or any(part in ('', '.', '..') for part in path.parts)
                        or name != item.name.rstrip('/') or name in names):
                    raise ValueError('invalid archive path')
                names.add(name)
                directories.update(str(parent) for parent in path.parents if str(parent) != '.')
                if item.isdir():
                    directories.add(name)
                elif item.isfile() and item.size <= 128 * 1024 * 1024:
                    entry = archive.extractfile(item)
                    if entry is None:
                        raise ValueError('missing archive entry')
                    files[name] = sha(entry)
                else:
                    raise ValueError('unsupported archive entry')
        stream.seek(0)
        after = os.fstat(stream.fileno())
        if sha(stream) != expected_sha or (before.st_dev, before.st_ino, before.st_size) != (after.st_dev, after.st_ino, after.st_size):
            raise ValueError('archive changed')

    if overrides is not None:
        if (not isinstance(overrides, dict) or not set(overrides).issubset(files)
                or any(not isinstance(value, str) or re.fullmatch('[0-9a-f]{64}', value) is None
                       for value in overrides.values())):
            raise ValueError('invalid source overrides')
        files.update(overrides)

    actual_files, actual_directories = set(), set()
    def fail(error):
        raise error
    for parent, subdirs, entries in os.walk(source, followlinks=False, onerror=fail):
        for name in subdirs:
            path = Path(parent) / name
            relative = path.relative_to(source).as_posix()
            if (not stat.S_ISDIR(path.lstat().st_mode) or path.resolve(strict=True) != path
                    or relative not in directories):
                raise ValueError('unexpected source directory')
            actual_directories.add(relative)
        for name in entries:
            path = Path(parent) / name
            relative = path.relative_to(source).as_posix()
            info = path.lstat()
            if (relative not in files or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or path.resolve(strict=True) != path):
                raise ValueError('unexpected source file')
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
            with os.fdopen(fd, 'rb') as entry:
                opened = os.fstat(entry.fileno())
                if ((info.st_dev, info.st_ino, info.st_size) != (opened.st_dev, opened.st_ino, opened.st_size)
                        or sha(entry) != files[relative]):
                    raise ValueError('source content differs')
            actual_files.add(relative)
    if actual_files != set(files) or actual_directories != directories:
        raise ValueError('incomplete source inventory')
    return len(actual_files), len(actual_directories)


if __name__ == '__main__':
    root = Path('/root/fdec315-selected-q5-python-20261207')
    result = verify(root / 'public-source-92c0a29.tar', root / 'source',
                    'b2878feedfa34cc0ad2e80063f93b6529bee186b92f79c7064c51234a5303206')
    print('Public source inventory matches:', *result)
