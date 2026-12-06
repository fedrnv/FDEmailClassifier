#!/usr/bin/env python3
"""Build separate default and private test-only Q5 worker probes."""
import hashlib
import json
import os
import signal
import stat
import subprocess
import sys
import types
from pathlib import Path

ROOT=Path('/root/fdec295-q5-worker-20261206')
PREPARE_SHA='32930633aba26333870b1bfc0f6f04cce8cf1f40c07a4a06655a5ef8d8e3b06f'
PREPARE_CONTROLLER_SHA='89e6fabfb77abbf535dbb60f0a3ab22b5d1fa7e7da5a2890ab3f0600c068abbc'

def load_prepare():
    path=ROOT/'prepare_worker.py'; fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info=os.fstat(file.fileno()); data=file.read(65537)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)&0o077
            or len(data)>65536 or hashlib.sha256(data).hexdigest()!=PREPARE_SHA):
        raise RuntimeError('worker preparer changed')
    module=types.ModuleType('fdec295_worker_preparer'); module.__file__=str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def save(path,data):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(data,file,sort_keys=True,separators=(',',':')); file.flush(); os.fsync(file.fileno())

def verify_preparation(prepare):
    report=ROOT/'worker-preparation.json'; terminal=ROOT/'worker-prepare-terminal.json'
    guard=ROOT/'guard-list.txt'; probe=ROOT/'worker_probe_q5.rs'; archive=ROOT/'source.tar'
    for path in (report,terminal,guard,probe,archive): prepare.private(path)
    report_bytes=report.read_bytes(); terminal_bytes=terminal.read_bytes()
    report_sha=hashlib.sha256(report_bytes).hexdigest(); terminal_sha=hashlib.sha256(terminal_bytes).hexdigest()
    record=json.loads(report_bytes); proof=json.loads(terminal_bytes); state=proof.get('state',{})
    if (proof.get('schema')!='fdec295-worker-preparation-terminal/v1' or proof.get('phase')!='complete'
            or proof.get('unit')!='fdec295-prepare-worker'
            or tuple(state.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                !=('loaded','active','exited','success','1','0')
            or state.get('ControlGroup') not in ('','/system.slice/fdec295-prepare-worker.service')
            or proof.get('preparer_sha256')!=PREPARE_SHA or proof.get('controller_sha256')!=PREPARE_CONTROLLER_SHA
            or proof.get('report_sha256')!=report_sha or proof.get('guard_sha256')!=prepare.sha(guard)
            or proof.get('probe_sha256')!=prepare.sha(probe) or proof.get('source_archive_sha256')!=prepare.sha(archive)
            or record.get('schema')!='fdec295-worker-preparation/v1' or record.get('phase')!='complete'
            or record.get('source_revision')!='042853b' or record.get('test_only') is not True):
        raise RuntimeError('worker preparation proof mismatch')
    group=Path('/sys/fs/cgroup/system.slice/fdec295-prepare-worker.service')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0':
        raise RuntimeError('worker preparation still running')
    if os.path.lexists(ROOT/'worker-prepare-uncertain.json'): raise RuntimeError('worker preparation requires reconciliation')
    verified=prepare.verify()
    if record.get('verified')!=verified or prepare.sha(report)!=report_sha or prepare.sha(terminal)!=terminal_sha:
        raise RuntimeError('worker preparation inputs changed')
    return {'verified':verified,'preparation_sha256':report_sha,'preparation_terminal_sha256':terminal_sha}

def main():
    os.umask(0o077)
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or sys.argv[1:]: raise RuntimeError('invalid worker build')
    prepare=load_prepare(); prepare.private(ROOT,True)
    common=prepare.load_selected_gate().load_gate().converter_module().load_previous().load_old().load_common()
    group=common.isolation('fdec295-build-worker'); before=verify_preparation(prepare)
    for name in ('target-default','target-private','default-build.log','private-build.log','worker-build-attestation.json'):
        if os.path.lexists(ROOT/name): raise RuntimeError('existing build attempt requires reconciliation')
    metadata=json.loads((ROOT/'selected/metadata.json').read_bytes())
    manifest=json.loads((ROOT/'selected/manifest.bin').read_bytes())
    def identity(name):
        rows=[row for row in manifest['files'] if row['path']==name]
        if len(rows)!=1: raise RuntimeError('ambiguous adapter')
        return rows[0]['sha256'].encode('ascii')
    protected=[metadata['q5_sha256'].encode('ascii'),identity('providers/833_step650/adapter-f16.gguf'),
               identity('providers/1234_step960/adapter-f16.gguf')]
    result={}
    for mode in ('default','private'):
        target=ROOT/('target-'+mode); target.mkdir(mode=0o700)
        env={'PATH':'/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin',
             'CARGO_HOME':'/root/fdec-linux-build-20261204/cargo','RUSTUP_HOME':'/root/fdec-linux-build-20261204/rustup',
             'CARGO_TARGET_DIR':str(target),'FDEC_LLAMA_CPP_DIR':'/root/fdec-linux-build-20261204/llama',
             'CMAKE_BUILD_PARALLEL_LEVEL':'2','CARGO_BUILD_JOBS':'2','LC_ALL':'C.UTF-8'}
        if mode=='private': env['FDEC_PRIVATE_SHARED_GUARD_FILE']=str(ROOT/'guard-list.txt')
        command=['cargo','test','--offline','--locked','--release','-p','fdemailclassifier-core',
                 '--features','llama-cpp-shared-lora,llama-cpp-avx2,synthetic-fixtures','--lib','--no-run']
        fd=os.open(ROOT/(mode+'-build.log'),os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as output:
            child=subprocess.Popen(command,cwd=ROOT/'source',env=env,stdin=subprocess.DEVNULL,
                                   stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
            try: code=child.wait(timeout=1200)
            except BaseException:
                if child.poll() is None: os.killpg(child.pid,signal.SIGKILL); child.wait()
                raise
            output.flush(); os.fsync(output.fileno())
        if code!=0: raise RuntimeError('build failed; inspect private log')
        binaries=[p for p in (target/'release/deps').glob('fdemailclassifier_core-*') if p.is_file() and p.stat().st_mode&0o111]
        if len(binaries)!=1: raise RuntimeError('ambiguous test executable')
        binary=binaries[0]; info=binary.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or binary.resolve(strict=True)!=binary:
            raise RuntimeError('invalid test executable')
        os.chmod(binary,0o700); data=binary.read_bytes(); hits=[digest in data for digest in protected]
        if hits!=([False]*3 if mode=='default' else [True]*3): raise RuntimeError('guard identity scan failed')
        if verify_preparation(prepare)!=before: raise RuntimeError('worker build inputs changed')
        result[mode]={'binary':str(binary),'sha256':prepare.sha(binary),
                      'log_sha256':prepare.sha(ROOT/(mode+'-build.log')),'qualified_identity_count':sum(hits)}
    events={k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1)!=0 for k in ('oom','oom_kill','max')): raise RuntimeError('resource limit event')
    save(ROOT/'worker-build-attestation.json',{'schema':'fdec295-worker-build/v1','phase':'complete',
         'source_revision':'042853b','test_only':True,'inputs':before,'builds':result,'events':events})
    print('Default and private Q5 worker probes built and checked.')

if __name__=='__main__': main()
