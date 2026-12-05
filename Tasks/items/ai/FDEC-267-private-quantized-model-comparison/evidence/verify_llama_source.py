#!/usr/bin/env python3
"""Verify the complete pinned llama.cpp working tree without trusting Git flags."""
import subprocess
from pathlib import Path

SOURCE = Path('/root/fdec-linux-build-20261204/llama')
REVISION = '29b52d398b294509746ec0a3f28948a3107c0213'


def git(*args, data=None):
    environment = {'PATH':'/usr/bin:/bin', 'LC_ALL':'C', 'GIT_NO_REPLACE_OBJECTS':'1',
                   'GIT_CONFIG_NOSYSTEM':'1', 'GIT_CONFIG_GLOBAL':'/dev/null', 'GIT_TERMINAL_PROMPT':'0'}
    return subprocess.run(['git', '-c', 'core.fsmonitor=false', *args], cwd=SOURCE, input=data,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment, check=True).stdout


def main():
    if git('rev-parse', 'HEAD').strip().decode('ascii') != REVISION:
        raise RuntimeError('source revision mismatch')
    if git('status', '--porcelain', '--untracked-files=normal'):
        raise RuntimeError('unexpected source changes')
    flags = git('ls-files', '-v', '-z', '--cached').split(b'\0')
    if not flags[-1] == b'' or not flags[:-1] or any(not item.startswith(b'H ') or len(item) <= 2 for item in flags[:-1]):
        raise RuntimeError('unexpected index flags')
    ignored = git('ls-files', '--others', '--ignored', '--exclude-standard', '-z')
    if ignored:
        if not ignored.endswith(b'\0'):
            raise RuntimeError('invalid ignored inventory')
        for path in ignored[:-1].split(b'\0'):
            if not ((path.startswith(b'conversion/__pycache__/') or path.startswith(b'gguf-py/gguf/__pycache__/'))
                    and path.endswith(b'.pyc')):
                raise RuntimeError('unexpected ignored source')
    tree = git('ls-tree', '-r', '-z', '--full-tree', REVISION)
    if not tree.endswith(b'\0'):
        raise RuntimeError('invalid tree inventory')
    paths, hashes = [], []
    for entry in tree[:-1].split(b'\0'):
        header, path = entry.split(b'\t', 1)
        mode, kind, digest = header.split(b' ')
        if (mode not in (b'100644', b'100755') or kind != b'blob' or len(digest) != 40
                or not path or path.startswith(b'"') or b'\n' in path or b'\r' in path):
            raise RuntimeError('unsupported tree entry')
        paths.append(path); hashes.append(digest)
    if not paths:
        raise RuntimeError('empty source tree')
    observed = git('hash-object', '--no-filters', '--stdin-paths', data=b'\n'.join(paths)+b'\n').splitlines()
    if observed != hashes:
        raise RuntimeError('source contents differ from pinned tree')
    if (SOURCE/'LICENSE').read_bytes() != git('show', REVISION+':LICENSE'):
        raise RuntimeError('license mismatch')
    print('PASS: pinned source tree verified;', len(paths), 'tracked files')


if __name__ == '__main__':
    main()
