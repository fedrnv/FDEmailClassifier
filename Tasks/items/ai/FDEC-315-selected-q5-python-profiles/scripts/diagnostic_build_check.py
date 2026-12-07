#!/usr/bin/env python3
"""Check isolated build inputs and stage lock-bound offline dependencies."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import types

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
WORK = ROOT / 'diagnostic-build-v1'
ARCHIVE_SHA = 'b2878feedfa34cc0ad2e80063f93b6529bee186b92f79c7064c51234a5303206'
OVERRIDES = {'crates/core/src/runtime/selected/shared.rs': 'ccb4415755c73488388c72d10d7a1f9151fbbda122666fce1b2b892026561ae9',
             'crates/core/src/inference/native.rs': 'adacbc19f03af7430c3b544ba59bd7083436178f54004cbd11e3d42838c9734a'}
TOOLCHAIN = Path('/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin')
LLAMA_CHECK = Path('/root/fdec313-q5-adaptive-v2-20261207/source/Tasks/items/ai/'
                   'FDEC-267-private-quantized-model-comparison/evidence/verify_llama_source.py')
PRIOR = Path('/root/fdec313-q5-adaptive-v2-20261207/protected_inputs.py')
REGISTRY = Path('/root/fdec313-q5-adaptive-v2-20261207/case-launcher-code-v1/offline_registry.py')
TOOLS = {TOOLCHAIN / 'cargo': 'ff3022fcbd13b08434ea7afde9a0ef9d5b3f5c17b5fc7a40031be3ee000a6a24',
         TOOLCHAIN / 'rustc': '3690cc576ede140504698405d5d8fa3826aaadbe71699c6c4ed0a565d6f493e2',
         LLAMA_CHECK: 'fc7f3afb47fb4bea63b8820c4b8fbaf09511152693ccb960cd2fbcc23bbf24ae'}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load_pinned(name, path, expected):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid build helper')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        data = stream.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024 or hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('build helper differs')
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('pre', 'stage', 'post'):
        raise RuntimeError('invalid build-check invocation')
    mode = sys.argv[1]
    isolation = load_pinned('fdec315_isolation', ROOT / 'verify_prior_v3.py',
                            'd18a4d12f2adba5c69372439df02cfef21ad778875937c65d540bb5c713cd639')
    isolation.UNIT = 'fdec315-diagnostic-build-v1'
    isolation.check_isolation()
    source = load_pinned('fdec315_source', ROOT / 'source_check.py',
                         '3cba95b7846ecc5e53e033314470f27eacad14edbbb401b49c7a11c0d20d4cc0')
    registry = load_pinned('fdec315_registry', REGISTRY,
                           '2e0ca2fe181519a467322dc4c40aa8875c8c999b74b7ba9c09ba45850c3336b8')
    tree = ROOT / 'diagnostic-source-v1'
    source.verify(ROOT / 'public-source-92c0a29.tar', tree, ARCHIVE_SHA, OVERRIDES)
    lock = (tree / 'bindings/python/Cargo.lock').read_bytes()
    if mode == 'stage':
        summary = {variant: registry.stage(lock, Path('/root/fdec032-quantized-python-20261207/cargo-wheel-v1/registry'),
                                           WORK / ('cargo-' + variant))
                   for variant in ('default', 'private')}
        if summary['default'] != summary['private']:
            raise RuntimeError('offline registry inputs differ')
        save(WORK / 'registry-state-v1.json', json.dumps(summary, sort_keys=True).encode('ascii'))
        return
    for path, expected in TOOLS.items():
        if sha(path) != expected:
            raise RuntimeError('build tool differs')
    for parent in (Path('/'), Path('/root'), ROOT, tree):
        if any(os.path.lexists(parent / '.cargo' / name) for name in ('config', 'config.toml')):
            raise RuntimeError('unexpected Cargo configuration')
    if any(os.path.lexists(WORK / ('cargo-' + variant) / name)
           for variant in ('default', 'private') for name in ('config', 'config.toml')):
        raise RuntimeError('unexpected Cargo home configuration')
    result = subprocess.run(['/usr/bin/python3', '-I', '-B', str(LLAMA_CHECK)],
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'},
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode or b'PASS: pinned source tree verified; 4607 tracked files' not in result.stdout:
        raise RuntimeError('native source verification failed')
    previous = load_pinned('fdec315_selected', PRIOR,
                           'a2cb284524e4935b2572cf291e6d3e45217e993c9baba436f444377eb62853e9')
    state = previous.verify()
    guard = load_pinned('fdec315_guard', ROOT / 'guard_check.py',
                        '419ff316e9a52becb409a0df49a7185fe53a6cd656bea2b636844b7b62da2945')
    selected = Path('/root/fdec295-q5-worker-20261206')
    guard.validate(guard.private_read(selected / 'guard-list.txt'),
                   json.loads(guard.private_read(selected / 'selected/manifest.bin')),
                   json.loads(guard.private_read(selected / 'selected/metadata.json')))
    tool_paths = ['/usr/bin/cc', '/usr/bin/c++', '/usr/bin/cmake', '/usr/bin/gmake', '/usr/bin/git',
                  '/root/fdec032-quantized-python-20261207/packaging-env-v1/bin/maturin',
                  '/root/fdec032-quantized-python-20261207/packaging-env-v1/bin/python']
    tool_state = {path: sha(Path(path).resolve(strict=True)) for path in tool_paths}
    evidence = json.dumps({'selected': state, 'tools': tool_state}, sort_keys=True, separators=(',', ':')).encode('ascii')
    state_file = ROOT / 'diagnostic-build-input-v1.json'
    if mode == 'pre':
        save(state_file, evidence)
    else:
        if state_file.read_bytes() != evidence:
            raise RuntimeError('build inputs changed')
        expected = json.loads((WORK / 'registry-state-v1.json').read_bytes())
        for variant in ('default', 'private'):
            if registry.verify_staged(lock, WORK / ('cargo-' + variant)) != expected[variant]:
                raise RuntimeError('offline registry changed')
    print('Diagnostic build inputs verified:', mode)


if __name__ == '__main__':
    main()
