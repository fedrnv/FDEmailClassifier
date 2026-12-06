#!/usr/bin/env python3
"""Start one Q5 worker case once and durably retain terminal state."""
import fcntl
import hashlib
import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path('/root/fdec295-q5-worker-20261206')
RUNNER=ROOT/'run_worker_case.py'
RUNNER_SHA='c898f27597a9c7019a7a1964062e197805a18da36c52ad0bf9fb62ab44b91f53'
PYTHON=Path('/root/fdec267-quantization-20261205/venv/bin/python')
PYTHON_REAL=Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA='0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
FIELDS=('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def private(path,directory=False):
    info=path.lstat(); kind=stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077
            or path.resolve(strict=True)!=path or (not directory and info.st_nlink!=1)):
        raise RuntimeError('invalid private controller object')

def save(path,data):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(data,file,sort_keys=True,separators=(',',':')); file.flush(); os.fsync(file.fileno())

def sync_root():
    fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try: os.fsync(fd)
    finally: os.close(fd)

def show(unit):
    result=subprocess.run(['/usr/bin/systemctl','show',unit+'.service','--no-pager']+
                          ['--property='+field for field in FIELDS],stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
    fields={}
    for line in result.stdout.splitlines():
        key,sep,value=line.partition('=')
        if not sep or key in fields: raise RuntimeError('ambiguous unit status')
        fields[key]=value
    if result.returncode not in (0,4) or set(fields)!=set(FIELDS): raise RuntimeError('unit status unavailable')
    return fields

def empty(unit):
    group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0':
        raise RuntimeError('existing cgroup requires reconciliation')

def require_default():
    terminal=ROOT/'default-terminal.json'; case=ROOT/'default-case.json'; output=ROOT/'default.jsonl'
    build=ROOT/'worker-build-attestation.json'; build_terminal=ROOT/'worker-build-terminal.json'
    for path in (terminal,case,output,build,build_terminal): private(path)
    proof=json.loads(terminal.read_bytes()); report=json.loads(case.read_bytes())
    state=proof.get('state',{})
    if (proof.get('schema')!='fdec295-worker-terminal/v1' or proof.get('phase')!='complete'
            or proof.get('unit')!='fdec295-case-default' or proof.get('runner_sha256')!=RUNNER_SHA
            or proof.get('controller_sha256')!=sha(Path(__file__))
            or tuple(state.get(k) for k in FIELDS[:6])!=('loaded','active','exited','success','1','0')
            or state.get('ControlGroup') not in ('','/system.slice/fdec295-case-default.service')
            or proof.get('case_sha256')!=sha(case) or proof.get('output_sha256')!=sha(output)
            or proof.get('build_sha256')!=sha(build) or proof.get('build_terminal_sha256')!=sha(build_terminal)
            or report.get('build_sha256')!=proof.get('build_sha256')
            or report.get('build_terminal_sha256')!=proof.get('build_terminal_sha256')
            or report.get('schema')!='fdec295-worker-case/v1' or report.get('phase')!='complete'
            or report.get('mode')!='default' or report.get('mask')!=0 or report.get('test_only') is not True
            or report.get('real_mail') is not False or report.get('output_sha256')!=sha(output)):
        raise RuntimeError('default control proof missing or changed')
    rows=[json.loads(line) for line in output.read_bytes().splitlines()]
    if len(rows)!=3 or rows[1].get('outcome')!='error' or rows[1].get('error')!='ClassificationFailed' or rows[1].get('native_decode_calls')!=0:
        raise RuntimeError('default control did not deny')

def main():
    os.umask(0o077)
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or sys.argv[1:] not in (['0'],['7']):
        raise RuntimeError('invalid case request')
    mask=int(sys.argv[1]); mode='default' if mask==0 else 'profile-7'; unit='fdec295-case-'+mode
    private(ROOT,True); private(RUNNER)
    if sha(RUNNER)!=RUNNER_SHA: raise RuntimeError('runner changed')
    info=PYTHON_REAL.lstat()
    if (PYTHON.resolve(strict=True)!=PYTHON_REAL or not stat.S_ISREG(info.st_mode) or info.st_uid!=0
            or stat.S_IMODE(info.st_mode)&0o022 or sha(PYTHON_REAL)!=PYTHON_SHA):
        raise RuntimeError('interpreter changed')
    fd=os.open(ROOT/'worker-case.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    info=os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)&0o077:
        raise RuntimeError('invalid case lock')
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    for name in ('default','profile-7'):
        if os.path.lexists(ROOT/(name+'-start-uncertain.json')): raise RuntimeError('uncertain start requires reconciliation')
        previous='fdec295-case-'+name
        if show(previous)['LoadState']!='not-found': raise RuntimeError('existing unit requires reconciliation')
        empty(previous)
    if mask==7: require_default()
    for suffix in ('.jsonl','-case.json','-stdout.log','-stderr.log','-terminal.json','-unit.stderr'):
        if os.path.lexists(ROOT/(mode+suffix)): raise RuntimeError('case already attempted')
    command=['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block','--property=RemainAfterExit=yes',
        '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
        '--property=MemoryMax=9663676416','--property=MemorySwapMax=0','--property=CPUQuota=200%',
        '--property=TasksMax=128','--property=RuntimeMaxSec=3600','--property=LimitCORE=0','--property=UMask=0077',
        '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),'--property=NoNewPrivileges=yes',
        '--property=PrivateTmp=yes','--property=StandardInput=null','--property=StandardOutput=null',
        '--property=StandardError=file:'+str(ROOT/(mode+'-unit.stderr')),'/usr/bin/env','-i',
        'PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',str(PYTHON),'-I','-B',str(RUNNER),str(mask)]
    intent=ROOT/(mode+'-start-uncertain.json')
    save(intent,{'schema':'fdec295-uncertain-start/v1','unit':unit,'runner_sha256':RUNNER_SHA}); sync_root()
    started=subprocess.run(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if started.returncode!=0: raise RuntimeError('start uncertain; reconcile before retry')
    deadline=time.monotonic()+3630; appearance=time.monotonic()+30; observed=False
    while True:
        state=show(unit)
        if tuple(state[k] for k in FIELDS[:6])==('loaded','active','exited','success','1','0'): break
        if state['LoadState']=='loaded' and state['ActiveState'] in ('activating','active','failed'): observed=True
        if not observed and time.monotonic()>=appearance: raise RuntimeError('start requires reconciliation')
        if (observed and state['ActiveState'] in ('failed','inactive')) or time.monotonic()>=deadline:
            raise RuntimeError('case failed or terminal unavailable; reconcile')
        time.sleep(2)
    if state['ControlGroup'] not in ('','/system.slice/'+unit+'.service'): raise RuntimeError('unexpected cgroup')
    empty(unit)
    case=ROOT/(mode+'-case.json'); output=ROOT/(mode+'.jsonl')
    build=ROOT/'worker-build-attestation.json'; build_terminal=ROOT/'worker-build-terminal.json'
    for path in (case,output,build,build_terminal): private(path)
    record=json.loads(case.read_bytes())
    if (record.get('phase')!='complete' or record.get('mode')!=mode or record.get('output_sha256')!=sha(output)
            or record.get('build_sha256')!=sha(build) or record.get('build_terminal_sha256')!=sha(build_terminal)
            or sha(RUNNER)!=RUNNER_SHA):
        raise RuntimeError('terminal proof mismatch')
    save(ROOT/(mode+'-terminal.json'),{'schema':'fdec295-worker-terminal/v1','unit':unit,'phase':'complete',
         'state':state,'case_sha256':sha(case),'output_sha256':sha(output),'runner_sha256':RUNNER_SHA,
         'build_sha256':sha(build),'build_terminal_sha256':sha(build_terminal),'controller_sha256':sha(Path(__file__))})
    stopped=subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if stopped.returncode!=0: raise RuntimeError('completed unit stop failed')
    intent.unlink(); sync_root()
    print('Recorded isolated Q5 worker case:',mode)

if __name__=='__main__': main()
