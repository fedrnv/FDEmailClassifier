#!/usr/bin/env python3
"""Stage a fresh offline Cargo registry from lock-verified crate archives."""
import hashlib
import os
import re
import stat
import tomllib
from pathlib import Path

INDEX = 'index.crates.io-1949cf8c6b5b557f'
SOURCE = 'registry+https://github.com/rust-lang/crates.io-index'


def locked_crates(lock_data):
    document = tomllib.loads(lock_data.decode('utf-8'))
    if not isinstance(document.get('package'), list):
        raise ValueError('invalid Cargo lock')
    result = {}
    for package in document['package']:
        source = package.get('source')
        if source is None:
            continue
        if source != SOURCE:
            raise ValueError('unsupported dependency source')
        name, version, checksum = package.get('name'), package.get('version'), package.get('checksum')
        if (not isinstance(name, str) or re.fullmatch(r'[A-Za-z0-9_-]+', name) is None
                or not isinstance(version, str) or re.fullmatch(r'[A-Za-z0-9.+_-]+', version) is None
                or not isinstance(checksum, str) or re.fullmatch(r'[0-9a-f]{64}', checksum) is None):
            raise ValueError('invalid locked dependency')
        filename = name + '-' + version + '.crate'
        if filename in result:
            raise ValueError('duplicate locked dependency')
        result[filename] = checksum
    if not result:
        raise ValueError('empty locked registry')
    return result


def source_info(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022
            or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
        raise RuntimeError('invalid offline registry object')
    return info


def copy_file(source, destination, expected=None):
    info = source_info(source)
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    digest = hashlib.sha256()
    with os.fdopen(fd, 'rb') as input_file:
        before = os.fstat(input_file.fileno())
        identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
        if identity(info) != identity(before):
            raise RuntimeError('registry file changed')
        out_fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(out_fd, 'wb') as output:
            for block in iter(lambda: input_file.read(1024 * 1024), b''):
                digest.update(block)
                output.write(block)
            output.flush()
            os.fsync(output.fileno())
        if identity(os.fstat(input_file.fileno())) != identity(before):
            raise RuntimeError('registry file changed during copy')
    value = digest.hexdigest()
    if expected is not None and value != expected:
        raise RuntimeError('locked crate checksum differs')
    return value


def hash_file(path):
    info = source_info(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
        if identity(info) != identity(before):
            raise RuntimeError('registry file changed')
        value = hashlib.file_digest(file, 'sha256').hexdigest()
        if identity(os.fstat(file.fileno())) != identity(before):
            raise RuntimeError('registry file changed during read')
    return value


def index_summary(root):
    source_info(root, True)
    entries = []
    def traversal_error(error):
        raise error
    for parent, directories, files in os.walk(root, followlinks=False, onerror=traversal_error):
        for name in sorted(directories):
            source_info(Path(parent) / name, True)
        for name in sorted(files):
            path = Path(parent) / name
            entries.append((path.relative_to(root).as_posix(), hash_file(path)))
    if not entries:
        raise RuntimeError('offline index is empty')
    digest = hashlib.sha256(''.join(name + '\0' + value + '\n' for name, value in sorted(entries)).encode('utf-8')).hexdigest()
    return len(entries), digest


def verify_staged(lock_data, cargo_home):
    """Verify the copied index and each locked crate after a build."""
    crates = locked_crates(lock_data)
    registry = Path(cargo_home) / 'registry'
    index_root, cache_root = registry / 'index' / INDEX, registry / 'cache' / INDEX
    for path in (Path(cargo_home), registry, registry / 'index', index_root, registry / 'cache', cache_root):
        source_info(path, True)
    count, index_digest = index_summary(index_root)
    actual = {path.name for path in cache_root.iterdir()}
    if actual != set(crates):
        raise RuntimeError('offline crate inventory differs')
    for name, checksum in crates.items():
        if hash_file(cache_root / name) != checksum:
            raise RuntimeError('offline crate checksum differs')
    return {'crate_count': len(crates), 'index_files': count, 'index_sha256': index_digest}


def stage(lock_data, registry, destination):
    """Create a fresh Cargo home; never copy pre-extracted registry sources."""
    crates = locked_crates(lock_data)
    registry, destination = Path(registry), Path(destination)
    source_info(registry, True)
    index_root, cache_root = registry / 'index' / INDEX, registry / 'cache' / INDEX
    for path in (registry / 'index', index_root, registry / 'cache', cache_root):
        source_info(path, True)
    destination.mkdir(mode=0o700, exist_ok=False)
    (destination / 'registry').mkdir(mode=0o700)
    (destination / 'registry/index').mkdir(mode=0o700)
    target_index = destination / 'registry/index' / INDEX
    target_index.mkdir(mode=0o700)
    entries = []
    def traversal_error(error):
        raise error
    for parent, directories, files in os.walk(index_root, followlinks=False, onerror=traversal_error):
        relative = Path(parent).relative_to(index_root)
        for name in sorted(directories):
            source = Path(parent) / name
            source_info(source, True)
            (target_index / relative / name).mkdir(mode=0o700)
        for name in sorted(files):
            source = Path(parent) / name
            relative_file = relative / name
            value = copy_file(source, target_index / relative_file)
            entries.append((relative_file.as_posix(), value))
    if not entries:
        raise RuntimeError('offline index is empty')
    (destination / 'registry/cache').mkdir(mode=0o700)
    target_cache = destination / 'registry/cache' / INDEX
    target_cache.mkdir(mode=0o700)
    for name, checksum in sorted(crates.items()):
        copy_file(cache_root / name, target_cache / name, checksum)
    index_digest = hashlib.sha256(''.join(name + '\0' + digest + '\n' for name, digest in sorted(entries)).encode('utf-8')).hexdigest()
    return {'crate_count': len(crates), 'index_files': len(entries), 'index_sha256': index_digest}
