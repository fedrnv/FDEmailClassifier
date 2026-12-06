#!/usr/bin/env python3
"""Build and bind the closed CPU diagnostic to previously verified native code."""
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path('/root/fdec283-adapter-20261206')
OLD = Path('/root/fdec282-microbatch-20261205')
NATIVE = OLD / 'target-private/release/build/fdemailclassifier-core-3371d6d6c06af45a/out/fdec-native-build'
UPSTREAM = Path('/root/fdec-linux-build-20261204/llama')
SOURCE_SHA = '46723b24f8b407327124af2626b37dc0bd4751028a3b39f0e5329c7b6df28a0f'
SHIM_SHA = '9f7cf05073d412c1f90dbf66103d508cbdfa7b5fa49a24e087aaa6852922b374'
LIBS = ('llama-source/src/libllama.a', 'llama-source/ggml/src/libggml.a',
        'llama-source/ggml/src/libggml-cpu.a', 'llama-source/ggml/src/libggml-base.a')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def normalized_sha(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def main():
    if os.geteuid() != 0 or sys.argv[1:] not in (['build'], ['verify']):
        raise RuntimeError('invalid invocation')
    os.umask(0o077)
    info = ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
        raise RuntimeError('private workspace unavailable')
    source = ROOT / 'shared_base_probe.cpp'
    shim = OLD / 'source/crates/core/src/inference/native/shim.cpp'
    if sha(source) != SOURCE_SHA or normalized_sha(shim) != SHIM_SHA:
        raise RuntimeError('source identity mismatch')
    before = json.loads((OLD / 'token-build-before.json').read_bytes())
    after = json.loads((OLD / 'token-build-after.json').read_bytes())
    if before.get('stage') != 'before' or after.get('stage') != 'after' or before.get('phase') != 'complete':
        raise RuntimeError('prior native evidence unavailable')
    if {k: v for k, v in before.items() if k != 'stage'} != {k: v for k, v in after.items() if k != 'stage'}:
        raise RuntimeError('prior native evidence changed')
    libs = {name: sha(NATIVE / name) for name in LIBS}
    if libs != before['libraries_sha256']:
        raise RuntimeError('native library identity mismatch')
    verifier = Path('/root/fdec272-release-20261205/source/Tasks/items/ai/FDEC-267-private-quantized-model-comparison/evidence/verify_llama_source.py')
    if normalized_sha(verifier) != 'ba4b7e4d850b2661cfe15ed27178ee8b59bf0d2d6d52fd6a7c611ed2ea9658a3':
        raise RuntimeError('upstream verifier identity mismatch')
    subprocess.run(['/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'LC_ALL=C.UTF-8',
                    '/usr/bin/python3', '-I', '-B', str(verifier)], stdin=subprocess.DEVNULL, check=True)
    binary = ROOT / 'shared-base-probe-v3'
    proof = ROOT / 'probe-build-v3.json'
    if sys.argv[1] == 'build':
        if os.path.lexists(binary) or os.path.lexists(proof):
            raise RuntimeError('probe build already attempted')
        args = ['g++', '-O2', '-std=c++17', '-Wall', '-Wextra', '-Wpedantic', '-DGGML_USE_CPU',
                '-I' + str(UPSTREAM / 'include'), '-I' + str(UPSTREAM / 'ggml/include'),
                str(source), '-Wl,--start-group']
        args += [str(NATIVE / name) for name in LIBS]
        args += ['-Wl,--end-group', '-ldl', '-lpthread', '-lm', '-o', str(binary)]
        log = ROOT / 'probe-build-v3.stderr'
        fd = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stderr:
            subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=stderr,
                           env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8'}, timeout=300, check=True)
        os.chmod(binary, 0o700)
        result = {'source_sha256': SOURCE_SHA, 'shim_sha256': SHIM_SHA, 'libraries_sha256': libs,
                  'binary_sha256': sha(binary), 'small_microbatch': False, 'cuda': False, 'phase': 'complete'}
        fd = os.open(proof, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w', encoding='ascii') as f:
            json.dump(result, f, sort_keys=True)
    else:
        result = json.loads(proof.read_bytes())
        if result.get('phase') != 'complete' or result.get('source_sha256') != SOURCE_SHA or result.get('shim_sha256') != SHIM_SHA or result.get('libraries_sha256') != libs or result.get('binary_sha256') != sha(binary) or result.get('small_microbatch') is not False or result.get('cuda') is not False:
            raise RuntimeError('probe build binding changed')
    print('Private CPU probe and linked inputs verified.')


if __name__ == '__main__':
    main()
