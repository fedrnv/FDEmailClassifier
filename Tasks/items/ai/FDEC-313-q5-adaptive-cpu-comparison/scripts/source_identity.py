#!/usr/bin/env python3
"""Compare a private diagnostic source tree with two pinned public archives.

Only regular files and directories are supported. The caller must validate
ownership/access of the private root. No file is modified.
"""
import hashlib
import os
import stat
import tarfile
from pathlib import Path, PurePosixPath

BASE_SHA = '3c6d6cd420100843902355de52674c2387f77648ac37ca07f805e4d7205f9efc'
OVERLAY_SHA = '7a80cd2f244a6c867c2f85da45c619276fe463503f36ed6f475a8e3fbdedbaed'
OVERLAY_PREFIX = 'Tasks/items/ai/FDEC-313-q5-adaptive-cpu-comparison/scripts/'
TRANSFORMED = {
    'crates/core/src/runtime/selected/shared.rs': '0789b9c320f0a46c7fa17ace525f4dabf8d88a934236b8bc304f4da4214a68f5',
    'crates/core/src/inference/native/shim.cpp': 'd328487b5841d75ad0f80f5257ffec9405ac162beeae544660cbcf9bddc854f0',
    'crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs': '89bbb98abf97ff2bdb12d964e8c0ccf27809acc3d0be74ba1841678bc3745b61',
}


def sha_stream(file):
    digest = hashlib.sha256()
    for block in iter(lambda: file.read(1024 * 1024), b''):
        digest.update(block)
    return digest.hexdigest()


def safe_name(name):
    if not isinstance(name, str) or not name or '\\' in name:
        raise ValueError('invalid archive path')
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in ('', '.', '..') for part in path.parts) or str(path) != name.rstrip('/'):
        raise ValueError('invalid archive path')
    return str(path)


def archive_files(path, expected_sha):
    path = Path(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or path.resolve(strict=True) != path:
        raise ValueError('invalid archive file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
        if identity(info) != identity(before) or sha_stream(file) != expected_sha:
            raise ValueError('archive identity differs')
        file.seek(0)
        result, names, directories = {}, set(), set()
        with tarfile.open(fileobj=file, mode='r:*') as archive:
            for member in archive:
                name = safe_name(member.name)
                if name in names:
                    raise ValueError('duplicate archive path')
                names.add(name)
                directories.update(str(parent) for parent in PurePosixPath(name).parents if str(parent) != '.')
                if member.isdir():
                    directories.add(name)
                    continue
                if not member.isfile() or member.size > 128 * 1024 * 1024:
                    raise ValueError('unsupported archive member')
                stream = archive.extractfile(member)
                if stream is None:
                    raise ValueError('missing archive member')
                result[name] = sha_stream(stream)
        file.seek(0)
        if sha_stream(file) != expected_sha or identity(os.fstat(file.fileno())) != identity(before):
            raise ValueError('archive changed during verification')
    return result, directories


def verify(base, overlay, source, base_sha, overlay_sha, transformed, overlay_prefix):
    expected, expected_dirs = archive_files(base, base_sha)
    overlay_files, overlay_dirs = archive_files(overlay, overlay_sha)
    if not overlay_files or any(not name.startswith(overlay_prefix) for name in overlay_files):
        raise ValueError('overlay scope differs')
    expected.update(overlay_files)
    expected_dirs.update(overlay_dirs)
    if not isinstance(transformed, dict) or not transformed or not set(transformed).issubset(expected):
        raise ValueError('invalid transformation inventory')
    expected.update(transformed)
    source = Path(source)
    if not source.is_dir() or source.resolve(strict=True) != source:
        raise ValueError('invalid source directory')
    actual, actual_dirs = set(), set()
    def traversal_error(error):
        raise error
    for parent, directories, files in os.walk(source, followlinks=False, onerror=traversal_error):
        for name in directories:
            path = Path(parent) / name
            if not stat.S_ISDIR(path.lstat().st_mode) or path.resolve(strict=True) != path:
                raise ValueError('linked source directory')
            relative = path.relative_to(source).as_posix()
            if relative not in expected_dirs:
                raise ValueError('unexpected source directory')
            actual_dirs.add(relative)
        for name in files:
            path = Path(parent) / name
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or path.resolve(strict=True) != path:
                raise ValueError('invalid source file')
            relative = path.relative_to(source).as_posix()
            if relative in actual or relative not in expected:
                raise ValueError('unexpected source file')
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
            with os.fdopen(fd, 'rb') as file:
                before = os.fstat(file.fileno())
                identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
                if identity(info) != identity(before) or sha_stream(file) != expected[relative] or identity(os.fstat(file.fileno())) != identity(before):
                    raise ValueError('source file differs')
            actual.add(relative)
    if actual != set(expected) or actual_dirs != expected_dirs:
        raise ValueError('source inventory differs')
    return {'file_count': len(actual), 'directory_count': len(actual_dirs)}


def verify_candidate(base, overlay, source):
    """Use exactly the published FDEC-313 archives and three transformations."""
    return verify(base, overlay, source, BASE_SHA, OVERLAY_SHA, TRANSFORMED, OVERLAY_PREFIX)
