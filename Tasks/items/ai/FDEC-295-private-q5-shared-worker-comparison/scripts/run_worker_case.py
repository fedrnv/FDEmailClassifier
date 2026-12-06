#!/usr/bin/env python3
"""Run one bounded private Q5 worker case and retain protected details."""
import hashlib
import json
import os
import resource
import signal
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT=Path('/root/fdec295-q5-worker-20261206')
BUILDER_SHA='00621d2bb6af177886ad899cce109015efd5e6da6198acf8eaeb952f17816d64'
BUILD_CONTROLLER_SHA='7d87e48427ebffde624aa12d3e200e240e32383687c110915c3790ac212a2ba4'
TEST='models::selected::tests::shared_binding_tests::quantized_native_tests::fdec295_selected_q5_worker_probe'

def load_builder():
    path=ROOT/'build_worker.py'; fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info=os.fstat(file.fileno()); data=file.read(65537)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)&0o077
            or len(data)>65536 or hashlib.sha256(data).hexdigest()!=BUILDER_SHA):
        raise RuntimeError('worker builder changed')
    module=types.ModuleType('fdec295_worker_builder'); module.__file__=str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def save(path,data):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(data,file,sort_keys=True,separators=(',',':')); file.flush(); os.fsync(file.fileno())

def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or sys.argv[1:] not in (['0'],['7']):
        raise RuntimeError('invalid Q5 worker case')
    mask=int(sys.argv[1]); mode='default' if mask==0 else 'profile-7'
    builder=load_builder(); prepare=builder.load_prepare(); prepare.private(ROOT,True)
    common=prepare.load_selected_gate().load_gate().converter_module().load_previous().load_old().load_common()
    group=common.isolation('fdec295-case-'+mode); before=builder.verify_preparation(prepare)
    report=ROOT/'worker-build-attestation.json'; terminal=ROOT/'worker-build-terminal.json'
    for path in (report,terminal): prepare.private(path)
    report_bytes=report.read_bytes(); terminal_bytes=terminal.read_bytes()
    report_sha=hashlib.sha256(report_bytes).hexdigest(); terminal_sha=hashlib.sha256(terminal_bytes).hexdigest()
    build=json.loads(report_bytes); proof=json.loads(terminal_bytes); state=proof.get('state',{})
    if (proof.get('schema')!='fdec295-worker-build-terminal/v1' or proof.get('phase')!='complete'
            or proof.get('unit')!='fdec295-build-worker'
            or tuple(state.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                !=('loaded','active','exited','success','1','0')
            or state.get('ControlGroup') not in ('','/system.slice/fdec295-build-worker.service')
            or proof.get('builder_sha256')!=BUILDER_SHA or proof.get('controller_sha256')!=BUILD_CONTROLLER_SHA
            or proof.get('report_sha256')!=report_sha or proof.get('preparation_terminal_sha256')!=before['preparation_terminal_sha256']
            or build.get('schema')!='fdec295-worker-build/v1' or build.get('phase')!='complete'
            or build.get('source_revision')!='042853b' or build.get('test_only') is not True
            or build.get('inputs')!=before or set(build.get('builds',{}))!={'default','private'}):
        raise RuntimeError('worker build proof mismatch')
    build_group=Path('/sys/fs/cgroup/system.slice/fdec295-build-worker.service')
    if build_group.exists() and dict(line.split() for line in (build_group/'cgroup.events').read_text().splitlines()).get('populated')!='0':
        raise RuntimeError('worker build still running')
    if os.path.lexists(ROOT/'worker-build-uncertain.json'): raise RuntimeError('worker build needs reconciliation')
    for build_mode,count in (('default',0),('private',3)):
        item=build['builds'][build_mode]; binary=Path(item['binary']); log=ROOT/(build_mode+'-build.log')
        prepare.private(binary); prepare.private(log)
        if (binary.parent!=ROOT/('target-'+build_mode)/'release/deps' or not binary.name.startswith('fdemailclassifier_core-')
                or item.get('qualified_identity_count')!=count or prepare.sha(binary)!=item.get('sha256')
                or prepare.sha(log)!=item.get('log_sha256')):
            raise RuntimeError('worker build artifact mismatch')
    selected=build['builds']['default' if mask==0 else 'private']; binary=Path(selected['binary'])
    for suffix in ('.jsonl','-case.json','-stdout.log','-stderr.log'):
        if os.path.lexists(ROOT/(mode+suffix)): raise RuntimeError('worker case already attempted')
    stdout_fd=os.open(ROOT/(mode+'-stdout.log'),os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    stderr_fd=os.open(ROOT/(mode+'-stderr.log'),os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','FDEC295_ROOT':str(ROOT),'FDEC295_MASK':str(mask)}
    command=[str(binary),'--exact',TEST,'--ignored','--nocapture','--test-threads=1']; started=time.monotonic()
    with os.fdopen(stdout_fd,'wb') as stdout,os.fdopen(stderr_fd,'wb') as stderr:
        child=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,env=env,cwd=ROOT,start_new_session=True)
        try: code=child.wait(timeout=3300)
        except BaseException:
            if child.poll() is None: os.killpg(child.pid,signal.SIGKILL); child.wait()
            raise
        stdout.flush(); os.fsync(stdout.fileno()); stderr.flush(); os.fsync(stderr.fileno())
    elapsed=time.monotonic()-started; output=ROOT/(mode+'.jsonl')
    if code!=0 or not output.exists(): raise RuntimeError('worker probe failed; inspect private evidence')
    prepare.private(output); rows=[json.loads(line) for line in output.read_bytes().splitlines()]
    expected=1 if mask==0 else 24
    if (len(rows)!=expected+2 or rows[0].get('kind')!='start'
            or rows[-1]!={'kind':'complete','requests':expected,'snapshot_released':True}
            or [row.get('index') for row in rows[1:-1]]!=list(range(expected))):
        raise RuntimeError('incomplete worker records')
    if (builder.verify_preparation(prepare)!=before or prepare.sha(report)!=report_sha
            or prepare.sha(terminal)!=terminal_sha or prepare.sha(binary)!=selected['sha256']):
        raise RuntimeError('worker case inputs changed')
    for build_mode in ('default','private'):
        item=build['builds'][build_mode]
        if (prepare.sha(Path(item['binary']))!=item['sha256'] or prepare.sha(ROOT/(build_mode+'-build.log'))!=item['log_sha256']):
            raise RuntimeError('worker build outputs changed')
    events={k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1)!=0 for k in ('oom','oom_kill','max')): raise RuntimeError('resource limit event')
    save(ROOT/(mode+'-case.json'),{'schema':'fdec295-worker-case/v1','phase':'complete','mode':mode,'mask':mask,
         'test_only':True,'real_mail':False,'inputs':before,'binary_sha256':selected['sha256'],
         'build_sha256':report_sha,'build_terminal_sha256':terminal_sha,'output_sha256':prepare.sha(output),
         'stdout_sha256':prepare.sha(ROOT/(mode+'-stdout.log')),'stderr_sha256':prepare.sha(ROOT/(mode+'-stderr.log')),
         'elapsed_seconds':elapsed,'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss*1024,
         'cgroup_peak_bytes':int((group/'memory.peak').read_text()),'memory_events':events})
    print('Private Q5 worker case completed:',mode)

if __name__=='__main__': main()
