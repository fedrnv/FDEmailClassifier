#!/usr/bin/env python3
"""Start each isolated case once and record terminal status before stopping it."""
import hashlib
import fcntl
import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path('/root/fdec291-private-q8-guard-20261206')
RUNNER=ROOT/'source/Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts/run_case.py'
RUNNER_SHA='e14aa83e153c8cb80309d8fe093a5424d34ba4940665a4e57432dc9afbcc0338'
PYTHON=Path('/root/fdec267-quantization-20261205/venv/bin/python')
PYTHON_REAL=Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA='0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
FIELDS=('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def private(path,directory=False):
    info=path.lstat(); kind=stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077 or path.resolve(strict=True)!=path:
        raise RuntimeError('invalid private controller input')

def show(unit):
    cmd=['/usr/bin/systemctl','show',unit+'.service','--no-pager']+['--property='+key for key in FIELDS]
    result=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
    fields={}
    for line in result.stdout.splitlines():
        key,sep,value=line.partition('=')
        if not sep or key in fields: raise RuntimeError('ambiguous unit status')
        fields[key]=value
    if result.returncode not in (0,4) or set(fields)!=set(FIELDS): raise RuntimeError('unit status unavailable')
    return fields

def save(path,data):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as f:
        json.dump(data,f,sort_keys=True,separators=(',',':'));f.flush();os.fsync(f.fileno())

def sync_root():
    fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try: os.fsync(fd)
    finally: os.close(fd)

def reconcile_empty(unit):
    state=show(unit)
    if state['LoadState']!='not-found': raise RuntimeError('existing case unit requires reconciliation')
    group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if group.exists():
        values=dict(line.split() for line in (group/'cgroup.events').read_text().splitlines())
        if values.get('populated')!='0': raise RuntimeError('existing case cgroup requires reconciliation')

def require_default_proof():
    terminal=ROOT/'default-terminal.json';case=ROOT/'default-case.json';probe=ROOT/'default-probe.json'
    stdout=ROOT/'default-stdout.log';stderr=ROOT/'default-stderr.log'
    for path in (terminal,case,probe,stdout,stderr): private(path)
    proof=json.loads(terminal.read_bytes()); result=json.loads(case.read_bytes()); observation=json.loads(probe.read_bytes())
    state=proof.get('state',{})
    if (proof.get('schema')!='fdec291-terminal/v1' or proof.get('phase')!='complete'
            or proof.get('unit')!='fdec291-case-default' or proof.get('runner_sha256')!=RUNNER_SHA
            or proof.get('case_sha256')!=sha(case) or proof.get('probe_sha256')!=sha(probe)
            or tuple(state.get(k) for k in FIELDS[:6])!=('loaded','active','exited','success','1','0')
            or result.get('phase')!='complete' or result.get('mode')!='default'
            or result.get('runner_sha256')!=RUNNER_SHA or result.get('probe_sha256')!=sha(probe)
            or result.get('stdout_sha256')!=sha(stdout) or result.get('stderr_sha256')!=sha(stderr)
            or observation.get('schema')!='fdec291-probe/v1' or observation.get('mode')!='default'
            or observation.get('default_deny')!=3 or observation.get('safe_allow')!=0):
        raise RuntimeError('default control proof is missing or changed')

def main():
    os.umask(0o077)
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or sys.argv[1:] not in (['default'],['private']):
        raise RuntimeError('invalid controller request')
    mode=sys.argv[1];unit='fdec291-case-'+mode
    private(ROOT,directory=True)
    lock_fd=os.open(ROOT/'case.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    lock_info=os.fstat(lock_fd)
    if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_uid!=0 or lock_info.st_nlink!=1 or stat.S_IMODE(lock_info.st_mode)&0o077:
        raise RuntimeError('invalid case lock')
    fcntl.flock(lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    info=RUNNER.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)&0o022 or RUNNER.resolve(strict=True)!=RUNNER:
        raise RuntimeError('invalid runner file')
    if sha(RUNNER)!=RUNNER_SHA: raise RuntimeError('runner identity mismatch')
    info=PYTHON_REAL.lstat()
    if PYTHON.resolve(strict=True)!=PYTHON_REAL or not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o022 or sha(PYTHON_REAL)!=PYTHON_SHA:
        raise RuntimeError('private interpreter identity mismatch')
    for name in ('default','private'):
        if os.path.lexists(ROOT/(name+'-start-uncertain.json')): raise RuntimeError('uncertain start requires reconciliation')
        reconcile_empty('fdec291-case-'+name)
    if mode=='private': require_default_proof()
    for suffix in ('-case.json','-probe.json','-stdout.log','-stderr.log','-terminal.json','-unit.stderr'):
        if os.path.lexists(ROOT/(mode+suffix)): raise RuntimeError('case already attempted')
    cmd=['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block',
         '--property=RemainAfterExit=yes','--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
         '--property=MemoryMax=9663676416','--property=MemorySwapMax=0','--property=CPUQuota=200%',
         '--property=TasksMax=128','--property=RuntimeMaxSec=1800','--property=LimitCORE=0','--property=UMask=0077',
         '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),
         '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes',
         '--property=StandardInput=null','--property=StandardOutput=null',
         '--property=StandardError=file:'+str(ROOT/(mode+'-unit.stderr')),
         '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',str(PYTHON),'-I','-B',str(RUNNER),mode]
    intent=ROOT/(mode+'-start-uncertain.json')
    save(intent,{'schema':'fdec291-uncertain-start/v1','unit':unit})
    sync_root()
    started=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if started.returncode!=0: raise RuntimeError('case start returned failure; reconcile intent')
    deadline=time.monotonic()+1830; appearance=time.monotonic()+30; observed=False
    while True:
        state=show(unit)
        if (state['LoadState'],state['ActiveState'],state['SubState'],state['Result'],state['ExecMainCode'],state['ExecMainStatus']) == ('loaded','active','exited','success','1','0'):
            break
        if state['LoadState']=='loaded' and state['ActiveState'] in ('activating','active','failed'):
            observed=True
        if not observed and time.monotonic()>=appearance:
            raise RuntimeError('case start requires reconciliation')
        if (observed and state['ActiveState'] in ('failed','inactive')) or time.monotonic()>=deadline:
            raise RuntimeError('case failed or terminal status unavailable')
        time.sleep(2)
    expected='/system.slice/'+unit+'.service'
    if state['ControlGroup'] not in ('',expected): raise RuntimeError('unexpected terminal cgroup')
    group=Path('/sys/fs/cgroup')/expected.lstrip('/')
    if group.exists():
        values=dict(line.split() for line in (group/'cgroup.events').read_text().splitlines())
        if values.get('populated')!='0': raise RuntimeError('terminal cgroup not empty')
    case=ROOT/(mode+'-case.json'); probe=ROOT/(mode+'-probe.json')
    for path in (case,probe): private(path)
    if sha(RUNNER)!=RUNNER_SHA: raise RuntimeError('runner changed after case')
    record=json.loads(case.read_bytes())
    if record.get('phase')!='complete' or record.get('mode')!=mode or record.get('runner_sha256')!=RUNNER_SHA or record.get('probe_sha256')!=sha(probe):
        raise RuntimeError('terminal case proof mismatch')
    save(ROOT/(mode+'-terminal.json'),{'schema':'fdec291-terminal/v1','unit':unit,'phase':'complete',
         'state':state,'case_sha256':sha(case),'probe_sha256':sha(probe),'runner_sha256':RUNNER_SHA})
    stopped=subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if stopped.returncode!=0: raise RuntimeError('completed unit stop failed')
    intent.unlink()
    sync_root()
    print('Recorded isolated terminal case:',mode)

if __name__=='__main__':
    main()
