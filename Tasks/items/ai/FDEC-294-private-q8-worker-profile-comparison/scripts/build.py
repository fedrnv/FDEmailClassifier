#!/usr/bin/env python3
"""Build independent default/private worker probes without network access."""
import hashlib
import json
import os
import signal
import stat
import subprocess
import types
from pathlib import Path

ROOT = Path('/root/fdec294-q8-worker-20261206')
PREPARE_SHA = '71227502bf7fcaec8501a3e9731f452bc069726125cda969e76af6543b47c0d6'

def load_prepare():
    path = ROOT/'prepare.py'
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        info = os.fstat(file.fileno()); data = file.read(65537)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid preparation helper')
    if len(data) > 65536 or hashlib.sha256(data).hexdigest() != PREPARE_SHA:
        raise RuntimeError('preparation helper changed')
    module = types.ModuleType('fdec294_prepare'); module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module

def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(data, file, sort_keys=True, separators=(',', ':')); file.flush(); os.fsync(file.fileno())

def main():
    os.umask(0o077)
    if os.geteuid() != 0: raise RuntimeError('root required')
    prepare = load_prepare(); prepare.private(ROOT, True)
    common = prepare.load_old().load_common(); group = common.isolation('fdec294-build')
    before = prepare.verify()
    metadata = json.loads((prepare.OLD/'metadata.json').read_bytes())
    manifest = json.loads((prepare.OLD/'manifest.bin').read_bytes())
    def identity(name):
        rows = [row for row in manifest['files'] if row['path'] == name]
        if len(rows) != 1: raise RuntimeError('ambiguous role')
        return rows[0]['sha256'].encode('ascii')
    protected = [metadata['q8_sha256'].encode('ascii'),
                 identity('providers/833_step650/adapter-f16.gguf'),
                 identity('providers/1234_step960/adapter-f16.gguf')]
    result = {}
    for mode in ('default', 'private'):
        target = ROOT/('target-'+mode)
        target.mkdir(mode=0o700)
        env = {'PATH':'/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin',
               'CARGO_HOME':'/root/fdec-linux-build-20261204/cargo',
               'RUSTUP_HOME':'/root/fdec-linux-build-20261204/rustup',
               'CARGO_TARGET_DIR':str(target), 'FDEC_LLAMA_CPP_DIR':'/root/fdec-linux-build-20261204/llama',
               'CMAKE_BUILD_PARALLEL_LEVEL':'2', 'LC_ALL':'C.UTF-8'}
        if mode == 'private': env['FDEC_PRIVATE_SHARED_GUARD_FILE'] = str(prepare.OLD/'guard-list.txt')
        command = ['cargo','test','--offline','--locked','--release','-p','fdemailclassifier-core',
                   '--features','llama-cpp-shared-lora,llama-cpp-avx2,synthetic-fixtures','--lib','--no-run']
        fd = os.open(ROOT/(mode+'-build.log'), os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as output:
            child = subprocess.Popen(command, cwd=ROOT/'source', env=env, stdin=subprocess.DEVNULL,
                                     stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
            try: code = child.wait(timeout=1200)
            except BaseException:
                os.killpg(child.pid, signal.SIGKILL); child.wait(); raise
            output.flush(); os.fsync(output.fileno())
        if code != 0: raise RuntimeError('build failed; inspect private log')
        binaries = [path for path in (target/'release/deps').glob('fdemailclassifier_core-*')
                    if path.is_file() and path.stat().st_mode & 0o111]
        if len(binaries) != 1: raise RuntimeError('ambiguous test executable')
        binary = binaries[0]
        info = binary.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or binary.resolve(strict=True) != binary:
            raise RuntimeError('invalid test executable')
        os.chmod(binary, 0o700)
        content = binary.read_bytes()
        hits = [digest in content for digest in protected]
        if hits != ([False]*3 if mode == 'default' else [True]*3):
            raise RuntimeError('guard identity scan failed')
        if prepare.verify() != before: raise RuntimeError('build inputs changed')
        result[mode] = {'binary':str(binary),'sha256':prepare.sha(binary),
                        'log_sha256':prepare.sha(ROOT/(mode+'-build.log')),'qualified_identity_count':sum(hits)}
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')): raise RuntimeError('build resource failure')
    save(ROOT/'build-attestation.json', {'schema':'fdec294-build/v1','phase':'complete',
         'source_revision':'94d0506','test_only':True,'inputs':before,'builds':result,'events':events})
    print('Default and private worker probes built and checked.')

if __name__ == '__main__': main()
