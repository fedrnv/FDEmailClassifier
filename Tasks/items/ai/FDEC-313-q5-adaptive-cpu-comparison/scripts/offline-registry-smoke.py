#!/usr/bin/env python3
"""Exercise offline Cargo metadata using a fresh lock-verified registry."""
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
CODE = ROOT / 'offline-registry-smoke-code-v1'
WORK = ROOT / 'offline-registry-smoke-v1'
REGISTRY = Path('/root/fdec-linux-build-20261204/cargo/registry')
TOOLCHAIN = Path('/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin')
CARGO_SHA = 'ff3022fcbd13b08434ea7afde9a0ef9d5b3f5c17b5fc7a40031be3ee000a6a24'
LOCK_SHA = '337cba9d6ff4f3ed3f5db0047b3acfd509c1a049e8d99ce4e2561762fe810bc5'


def read(path, mode_mask):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & mode_mask or path.resolve(strict=True) != path):
        raise RuntimeError('invalid pinned file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read()
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after):
        raise RuntimeError('pinned file changed')
    return data


def main():
    if os.geteuid() != 0 or len(sys.argv) != 2 or re.fullmatch(r'[0-9a-f]{64}', sys.argv[1]) is None:
        raise RuntimeError('invalid smoke request')
    for path in (Path('/root'), ROOT, ROOT / 'source', CODE):
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
                or path.resolve(strict=True) != path):
            raise RuntimeError('invalid private directory')
    module_path = CODE / 'offline_registry.py'
    data = read(module_path, 0o077)
    if hashlib.sha256(data).hexdigest() != sys.argv[1]:
        raise RuntimeError('registry verifier identity differs')
    module = types.ModuleType('fdec313_offline_registry')
    module.__file__ = str(module_path)
    exec(compile(data, str(module_path), 'exec'), module.__dict__)
    lock_data = read(ROOT / 'source' / 'Cargo.lock', 0)
    if hashlib.sha256(lock_data).hexdigest() != LOCK_SHA or hashlib.sha256(read(TOOLCHAIN / 'cargo', 0o022)).hexdigest() != CARGO_SHA:
        raise RuntimeError('Cargo input identity differs')
    for parent in (Path('/'), Path('/root'), ROOT, ROOT / 'source'):
        for name in ('config', 'config.toml'):
            if os.path.lexists(parent / '.cargo' / name):
                raise RuntimeError('unexpected Cargo config')
    WORK.mkdir(mode=0o700, exist_ok=False)
    registry = module.stage(lock_data, REGISTRY, WORK / 'cargo-home')
    env = {'PATH': str(TOOLCHAIN) + ':/usr/bin:/bin', 'HOME': '/root', 'LC_ALL': 'C.UTF-8',
           'CARGO_HOME': str(WORK / 'cargo-home'), 'RUSTUP_HOME': '/root/fdec-linux-build-20261204/rustup',
           'CARGO_TARGET_DIR': str(WORK / 'target'), 'CARGO_NET_OFFLINE': 'true'}
    features = ','.join('fdemailclassifier-core/' + value for value in
                        ('llama-cpp-shared-lora', 'llama-cpp-avx2', 'llama-cpp-small-ubatch', 'synthetic-fixtures'))
    result = subprocess.run([str(TOOLCHAIN / 'cargo'), 'metadata', '--offline', '--locked', '--format-version', '1',
                             '--features', features],
                            cwd=ROOT / 'source', env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=180, check=True)
    if len(result.stdout) > 32 * 1024 * 1024:
        raise RuntimeError('Cargo metadata too large')
    metadata = json.loads(result.stdout)
    if not isinstance(metadata.get('packages'), list) or not metadata['packages']:
        raise RuntimeError('Cargo metadata incomplete')
    if hashlib.sha256(read(module_path, 0o077)).hexdigest() != sys.argv[1] or hashlib.sha256(read(ROOT / 'source' / 'Cargo.lock', 0)).hexdigest() != LOCK_SHA:
        raise RuntimeError('smoke inputs changed')
    summary = {'schema': 'fdec313-offline-registry-smoke/v1', 'phase': 'complete',
               'locked_crates': registry['crate_count'], 'index_files': registry['index_files'],
               'resolved_packages': len(metadata['packages'])}
    fd = os.open(WORK / 'summary.json', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(summary, file, sort_keys=True, separators=(',', ':'))
        file.flush()
        os.fsync(file.fileno())
    print('Offline Cargo registry smoke passed.')


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('Offline Cargo registry smoke failed.', file=sys.stderr)
        raise SystemExit(1)
