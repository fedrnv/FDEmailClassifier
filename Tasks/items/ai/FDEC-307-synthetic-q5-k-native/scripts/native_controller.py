#!/usr/bin/env python3
"""Start or reconcile exactly one synthetic Q5 native stage on the VPS."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

ROOT = Path('/root/fdec307-q5k-20261206-v2')
MODES = ('default','qualified','normal')
RUNNER_SHA = 'eda4f5e2044fcd19d1f29b85f36d89490a6745e98e1a050af5516e15586f682e'
SOURCE_SHA = 'a7df51efebdd3b57e87b93aa0ed36f3590c96e97694f06aa6555954a7f641854'
FIXTURE_SHA = 'ec0900660a67ac1101475a1442f1ef0c529e257eea277c83baa3cf1b148f5d6c'
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
BASH_SHA = '3efccc187bafa75ff1e37d246270ab3e7aa559f242c7a52bf3ec2a1b5450bdbd'
SYSTEM_PYTHON_SHA = '52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41'
FIELDS = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')


def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def private(path, directory=False):
    info=path.lstat(); kind=stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode)&0o077
            or path.resolve(strict=True)!=path or (not directory and info.st_nlink!=1)):
        raise RuntimeError('invalid private object')


def save(path,data):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as f: json.dump(data,f,sort_keys=True);f.flush();os.fsync(f.fileno())


def sync():
    fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)


def show(unit):
    p=subprocess.run(['/usr/bin/systemctl','show',unit+'.service','--no-pager']+['--property='+x for x in FIELDS],
                     stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
    data={}
    for line in p.stdout.splitlines():
        k,sep,v=line.partition('=')
        if not sep or k in data: raise RuntimeError('ambiguous unit')
        data[k]=v
    if p.returncode not in (0,4) or set(data)!=set(FIELDS): raise RuntimeError('unit unavailable')
    return data


def pinned():
    for path, digest in ((ROOT/'run_native.sh',RUNNER_SHA),(ROOT/'source.sha256',SOURCE_SHA),
                         (ROOT/'fixtures.sha256',FIXTURE_SHA)):
        private(path)
        if sha(path)!=digest: raise RuntimeError('pinned input changed')
    if Path(sys.executable).resolve(strict=True)!=PYTHON_REAL or sha(PYTHON_REAL)!=PYTHON_SHA:
        raise RuntimeError('interpreter changed')
    if sha(Path('/usr/bin/bash'))!=BASH_SHA: raise RuntimeError('shell changed')
    if sha(Path('/usr/bin/python3'))!=SYSTEM_PYTHON_SHA: raise RuntimeError('system interpreter changed')


def main():
    os.umask(0o077)
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or len(sys.argv)!=3: raise RuntimeError('invalid request')
    action,mode=sys.argv[1:]
    if action not in ('start','finish') or mode not in MODES: raise RuntimeError('invalid stage')
    private(Path('/root'),True); private(ROOT,True); pinned()
    lock=os.open(ROOT/'native-controller.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    info=os.fstat(lock)
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)&0o077:
        raise RuntimeError('invalid controller lock')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    unit='fdec307-'+mode; intent=ROOT/(mode+'-start-uncertain.json'); state=show(unit)
    if action=='start':
        fixture=show('fdec307-fixture-v2')
        if tuple(fixture[k] for k in FIELDS[:6])!=('loaded','active','exited','success','1','0'):
            raise RuntimeError('fixture stage not complete')
        fixture_group=Path('/sys/fs/cgroup/system.slice/fdec307-fixture-v2.service')
        if fixture_group.exists() and dict(x.split() for x in (fixture_group/'cgroup.events').read_text().splitlines()).get('populated')!='0':
            raise RuntimeError('fixture stage still populated')
        for earlier in MODES[:MODES.index(mode)]:
            path=ROOT/(earlier+'-terminal.json');private(path); proof=json.loads(path.read_bytes())
            result=ROOT/(earlier+'-result.json');private(result)
            data=json.loads(result.read_bytes())
            if (proof.get('phase')!='complete' or proof.get('mode')!=earlier or proof.get('unit')!='fdec307-'+earlier or proof.get('result_sha256')!=sha(result)
                    or data.get('phase')!='complete' or data.get('mode')!=earlier or data.get('runner')!=RUNNER_SHA
                    or data.get('source_manifest')!=SOURCE_SHA or data.get('fixture_manifest')!=FIXTURE_SHA
                    or tuple(proof.get('state',{}).get(k) for k in FIELDS[:6])!=('loaded','active','exited','success','1','0')):
                raise RuntimeError('prior proof invalid')
        for name in MODES:
            if os.path.lexists(ROOT/(name+'-start-uncertain.json')): raise RuntimeError('pending stage requires reconciliation')
            if show('fdec307-'+name)['LoadState']!='not-found': raise RuntimeError('existing unit requires reconciliation')
            group=Path('/sys/fs/cgroup/system.slice')/('fdec307-'+name+'.service')
            if group.exists() and dict(x.split() for x in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0':
                raise RuntimeError('concurrent stage')
        target=ROOT/('target-'+mode);private(target,True)
        if any(target.iterdir()): raise RuntimeError('target not empty')
        for suffix in ('-result.json','-terminal.json','-unit.stdout','-unit.stderr','-probe.stdout','-probe.stderr'):
            if os.path.lexists(ROOT/(mode+suffix)): raise RuntimeError('previous attempt exists')
        cmd=['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block',
             '--property=RemainAfterExit=yes','--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
             '--property=MemoryMax=9663676416','--property=MemorySwapMax=0','--property=CPUQuota=200%',
             '--property=TasksMax=128','--property=RuntimeMaxSec=5400','--property=LimitCORE=0','--property=UMask=0077',
             '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),'--property=NoNewPrivileges=yes',
             '--property=PrivateTmp=yes','--property=StandardInput=null',
             '--property=StandardOutput=file:'+str(ROOT/(mode+'-unit.stdout')),
             '--property=StandardError=file:'+str(ROOT/(mode+'-unit.stderr')),
             '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','/usr/bin/bash',str(ROOT/'run_native.sh'),mode]
        save(intent,{'unit':unit,'phase':'uncertain'});sync()
        result=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
        if result.returncode: raise RuntimeError('launch uncertain; reconcile the same unit')
        print('Started private stage:',mode);return
    private(intent)
    if json.loads(intent.read_bytes()).get('unit')!=unit: raise RuntimeError('wrong launch intent')
    terminal=ROOT/(mode+'-terminal.json')
    if os.path.lexists(terminal):
        private(terminal); proof=json.loads(terminal.read_bytes())
        result=ROOT/(mode+'-result.json'); private(result)
        data=json.loads(result.read_bytes())
        if (proof.get('phase')!='complete' or proof.get('mode')!=mode or proof.get('unit')!=unit
                or proof.get('result_sha256')!=sha(result)
                or tuple(proof.get('state',{}).get(k) for k in FIELDS[:6])!=('loaded','active','exited','success','1','0')
                or data.get('phase')!='complete' or data.get('mode')!=mode or data.get('runner')!=RUNNER_SHA
                or data.get('source_manifest')!=SOURCE_SHA or data.get('fixture_manifest')!=FIXTURE_SHA):
            raise RuntimeError('saved terminal proof invalid')
        group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
        if group.exists() and dict(x.split() for x in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0':
            raise RuntimeError('saved terminal unit still populated')
        if tuple(state[k] for k in FIELDS[:6])==('loaded','active','exited','success','1','0'):
            p=subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
            if p.returncode: raise RuntimeError('stop uncertain')
        elif not (state['LoadState']=='not-found' or (state['LoadState']=='loaded' and state['ActiveState']=='inactive' and state['ExecMainStatus']=='0')):
            raise RuntimeError('saved terminal unit state uncertain')
        intent.unlink();sync();print('Reconciled private terminal stage:',mode);return
    if tuple(state[k] for k in FIELDS[:6])!=('loaded','active','exited','success','1','0'):
        if state['LoadState']=='not-found' or state['ActiveState'] in ('active','activating'):
            print('Private stage still running or not yet observable:',mode);return
        raise RuntimeError('stage failed; inspect same unit and retained evidence')
    group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if state['ControlGroup'] not in ('','/system.slice/'+unit+'.service'): raise RuntimeError('wrong cgroup')
    if group.exists() and dict(x.split() for x in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0':
        raise RuntimeError('stage still populated')
    result=ROOT/(mode+'-result.json');private(result); data=json.loads(result.read_bytes())
    if (data.get('phase')!='complete' or data.get('mode')!=mode or data.get('runner')!=RUNNER_SHA
            or data.get('source_manifest')!=SOURCE_SHA or data.get('fixture_manifest')!=FIXTURE_SHA):
        raise RuntimeError('invalid result')
    pinned()
    save(terminal,{'phase':'complete','mode':mode,'unit':unit,'state':state,'result_sha256':sha(result)});sync()
    p=subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if p.returncode: raise RuntimeError('stop uncertain')
    intent.unlink();sync();print('Recorded private terminal stage:',mode)


if __name__=='__main__':
    main()
