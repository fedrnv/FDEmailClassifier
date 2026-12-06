#!/usr/bin/env python3
"""Build isolated default/private test executables after protected preflight."""
import hashlib
import json
import os
import signal
import stat
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec291-private-q8-guard-20261206')
VERIFY_SHA = '40d4556a3097b37ee1a393211c98464934722e2aed1490b1eca29c598de2a7e1'
SCRIPTS = ROOT/'source/Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts'

def verifier():
    for path in (Path('/root'), ROOT, ROOT/'source', ROOT/'source/Tasks', ROOT/'source/Tasks/items', ROOT/'source/Tasks/items/ai', SCRIPTS.parent, SCRIPTS):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid build bootstrap directory')
        if path in (Path('/root'),ROOT) and stat.S_IMODE(info.st_mode) != 0o700:
            raise RuntimeError('private build root is not owner-only')
    path = SCRIPTS/'verify_private.py'
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o022:
            raise RuntimeError('invalid build verifier')
        data = file.read(65537).replace(b'\r\n',b'\n')
    if len(data) > 65536 or hashlib.sha256(data).hexdigest() != VERIFY_SHA:
        raise RuntimeError('build verifier identity mismatch')
    module = types.ModuleType('fdec291_verifier'); module.__file__ = str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(data,file,sort_keys=True,separators=(',',':')); file.flush(); os.fsync(file.fileno())

def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13): raise RuntimeError('invalid build interpreter')
    check = verifier(); common = check.load_common(); group = common.isolation('fdec291-build')
    before = check.verify()
    self_sha = common.sha(Path(__file__))
    source = ROOT/'source'
    prepared = json.loads((ROOT/'preparation.json').read_bytes())
    for mode in ('default','private'):
        target = ROOT/('target-'+mode)
        common.private(target,directory=True)
        if any(target.iterdir()): raise RuntimeError('private build target is not fresh and empty')
    private_digests = [prepared['q8']['sha256'], prepared['components']['providers/833_step650/adapter-f16.gguf']['sha256'],
                       prepared['components']['providers/1234_step960/adapter-f16.gguf']['sha256']]
    results = {}
    for mode in ('default','private'):
        target = ROOT/('target-'+mode); common.private(target,directory=True)
        env = {'PATH':'/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin',
               'CARGO_HOME':'/root/fdec-linux-build-20261204/cargo','RUSTUP_HOME':'/root/fdec-linux-build-20261204/rustup',
               'CARGO_TARGET_DIR':str(target),'FDEC_LLAMA_CPP_DIR':'/root/fdec-linux-build-20261204/llama',
               'CMAKE_BUILD_PARALLEL_LEVEL':'2','LC_ALL':'C.UTF-8'}
        if mode == 'private': env['FDEC_PRIVATE_SHARED_GUARD_FILE'] = str(ROOT/'guard-list.txt')
        log = ROOT/('build-'+mode+'.log')
        fd = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        command = ['cargo','test','--offline','--locked','--release','-p','fdemailclassifier-core',
                   '--features','llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures',
                   '--lib','--no-run']
        with os.fdopen(fd,'wb') as output:
            proc = subprocess.Popen(command,cwd=source,env=env,stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
            try: code = proc.wait(timeout=1200)
            except BaseException:
                os.killpg(proc.pid,signal.SIGKILL); proc.wait(); raise
            output.flush(); os.fsync(output.fileno())
        if code != 0: raise RuntimeError('private test build failed; see protected log')
        for directory in (target, target/'release', target/'release/deps'):
            info = directory.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022 or directory.resolve(strict=True) != directory:
                raise RuntimeError('invalid artifact directory')
        binaries = []
        for path in (target/'release/deps').glob('fdemailclassifier_core-*'):
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1:
                raise RuntimeError('invalid artifact entry')
            if info.st_mode & 0o111: binaries.append(path)
        if len(binaries) != 1: raise RuntimeError('ambiguous build artifact')
        binary = binaries[0]; before_info = binary.lstat()
        fd = os.open(binary, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd,'rb') as file:
            info = os.fstat(file.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or (info.st_dev,info.st_ino) != (before_info.st_dev,before_info.st_ino):
                raise RuntimeError('artifact changed')
            os.fchmod(file.fileno(),0o700)
            content = file.read()
        common.private(binary)
        hits = [digest.encode('ascii') in content for digest in private_digests]
        if hits != ([False]*3 if mode=='default' else [True]*3):
            raise RuntimeError('build private identity scan mismatch')
        if check.verify() != before: raise RuntimeError('protected inputs changed during build')
        results[mode] = {'binary':str(binary),'sha256':common.sha(binary),'private_hits':sum(hits),'log_sha256':common.sha(log)}
    if common.sha(Path(__file__)) != self_sha: raise RuntimeError('build controller changed')
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')): raise RuntimeError('build resource failure')
    save(ROOT/'build-attestation.json',{'schema':'fdec291-build/v1','phase':'complete','test_only':True,
         'source_revision':'5d7465a','controller_sha256':self_sha,'verification':before,'builds':results,'events':events})
    print('Private and default test builds completed with protected identity checks.')

if __name__ == '__main__':
    main()
