#!/usr/bin/env python3
"""Create and verify a source-only GGUF Python package without bytecode."""
import io
import os
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path('/root/fdec283-adapter-20261206')
UPSTREAM = Path('/root/fdec-linux-build-20261204/llama')
CLEAN = ROOT/'gguf-py-clean-v1'
VERIFIER = Path('/root/fdec272-release-20261205/source/Tasks/items/ai/FDEC-267-private-quantized-model-comparison/evidence/verify_llama_source.py')
VERIFIER_SHA = 'ba4b7e4d850b2661cfe15ed27178ee8b59bf0d2d6d52fd6a7c611ed2ea9658a3'


def archive_files():
    import hashlib
    if hashlib.sha256(VERIFIER.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != VERIFIER_SHA:
        raise RuntimeError('source verifier mismatch')
    env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8', 'GIT_CONFIG_NOSYSTEM': '1',
           'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_NO_REPLACE_OBJECTS': '1'}
    subprocess.run(['/usr/bin/python3', '-I', '-B', str(VERIFIER)], env=env, stdin=subprocess.DEVNULL, check=True)
    raw = subprocess.check_output(['/usr/bin/git', '-C', str(UPSTREAM), 'archive', 'HEAD', 'gguf-py/gguf'], env=env)
    result = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:') as archive:
        for item in archive:
            path = Path(item.name)
            if path.is_absolute() or '..' in path.parts or item.issym() or item.islnk():
                raise RuntimeError('unsafe source archive')
            if not item.isfile() or path.suffix != '.py':
                continue
            relative = path.relative_to('gguf-py').as_posix()
            if relative in result or item.size > 2*1024*1024:
                raise RuntimeError('invalid GGUF source inventory')
            stream = archive.extractfile(item)
            if stream is None:
                raise RuntimeError('missing source')
            data = stream.read()
            current = UPSTREAM/path
            if not current.is_file() or current.is_symlink() or current.read_bytes() != data:
                raise RuntimeError('source tree changed')
            result[relative] = data
    if 'gguf/__init__.py' not in result:
        raise RuntimeError('missing GGUF package')
    return result


def verify(expected):
    info = CLEAN.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
        raise RuntimeError('invalid clean package directory')
    actual = set()
    for parent, directories, files in os.walk(CLEAN, followlinks=False):
        for name in directories:
            path = Path(parent)/name; info = path.lstat()
            if name == '__pycache__' or not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
                raise RuntimeError('invalid clean package subdirectory')
        for name in files:
            path = Path(parent)/name; info = path.lstat(); relative = path.relative_to(CLEAN).as_posix()
            if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or relative not in expected or path.read_bytes() != expected[relative]:
                raise RuntimeError('invalid clean package file')
            actual.add(relative)
    if actual != set(expected):
        raise RuntimeError('clean package inventory mismatch')


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.argv[1:] not in (['prepare'], ['verify']):
        raise RuntimeError('invalid invocation')
    root = ROOT.lstat()
    if not stat.S_ISDIR(root.st_mode) or root.st_uid != 0 or stat.S_IMODE(root.st_mode) != 0o700:
        raise RuntimeError('invalid workspace')
    expected = archive_files()
    if sys.argv[1] == 'prepare':
        CLEAN.mkdir(mode=0o700)
        for name, data in expected.items():
            path = CLEAN/name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as f:
                f.write(data)
    verify(expected)
    print('Verified source-only GGUF package without bytecode.')


if __name__ == '__main__':
    main()
