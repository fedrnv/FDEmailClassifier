#!/usr/bin/env python3
"""Start or reconcile exactly one private isolated stage."""
import fcntl
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path('/root/fdec305-selected-q8kv-20261206-v2')
PYTHON = Path('/root/fdec267-quantization-20261205/venv/bin/python')
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
MODES = ('prepare','build','technical-baseline','technical','deny','baseline-short','q8-short','baseline-long','q8-long','aggregate')
SCRIPTS = ('prepare.py','run.py','overlay.py','probe.rs','aggregate.py')
EXPECTED_CODE_SHA = '92832b23acd87f629d03523c765e65cbdd88464f5a86cf27763cfd2dd82ceb70'
FIELDS = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file,'sha256').hexdigest()


def private(path, directory=False):
    info = path.lstat()
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise RuntimeError('invalid private object')
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path:
        raise RuntimeError('private permissions invalid')
    if not directory and info.st_nlink != 1:
        raise RuntimeError('linked private object')


def read_private(path):
    private(path)
    info = path.lstat()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        opened = os.fstat(file.fileno())
        if (opened.st_dev,opened.st_ino,opened.st_nlink,opened.st_size) != (info.st_dev,info.st_ino,1,info.st_size):
            raise RuntimeError('private object changed')
        data = file.read()
        after = os.fstat(file.fileno())
        if (after.st_dev,after.st_ino,after.st_nlink,after.st_size) != (opened.st_dev,opened.st_ino,1,opened.st_size):
            raise RuntimeError('private object changed during read')
    return data


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(data, file, sort_keys=True, separators=(',',':'))
        file.flush()
        os.fsync(file.fileno())


def sync_root():
    fd = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def code():
    manifest = ROOT/'code-sha256.json'
    data = read_private(manifest)
    if hashlib.sha256(data).hexdigest() != EXPECTED_CODE_SHA:
        raise RuntimeError('diagnostic manifest is not pinned')
    entries = json.loads(data)
    if set(entries) != set(SCRIPTS):
        raise RuntimeError('unexpected code manifest')
    for name in SCRIPTS:
        path = ROOT/name
        if hashlib.sha256(read_private(path)).hexdigest() != entries[name]:
            raise RuntimeError('diagnostic code changed')
    return EXPECTED_CODE_SHA


def artifact(mode):
    return ROOT/('preparation.json' if mode == 'prepare' else 'build.json' if mode == 'build' else 'aggregate.json' if mode == 'aggregate' else mode+'-case.json')


def show(unit):
    proc = subprocess.run(['/usr/bin/systemctl','show',unit+'.service','--no-pager'] +
                          ['--property='+field for field in FIELDS], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
    fields = {}
    for line in proc.stdout.splitlines():
        key, sep, value = line.partition('=')
        if not sep or key in fields:
            raise RuntimeError('ambiguous unit status')
        fields[key] = value
    if proc.returncode not in (0,4) or set(fields) != set(FIELDS):
        raise RuntimeError('unit status unavailable')
    return fields


def check_previous(mode, manifest_sha):
    for previous in MODES[:MODES.index(mode)]:
        proof, result = ROOT/(previous+'-terminal.json'), artifact(previous)
        private(proof)
        private(result)
        record = json.loads(proof.read_bytes())
        state = record.get('state',{})
        if (record.get('stage') != previous or record.get('phase') != 'complete'
                or record.get('artifact_sha256') != sha(result) or record.get('code_sha256') != manifest_sha
                or tuple(state.get(k) for k in FIELDS[:6]) != ('loaded','active','exited','success','1','0')):
            raise RuntimeError('previous stage proof invalid')


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or len(sys.argv) != 3:
        raise RuntimeError('invalid controller request')
    action, mode = sys.argv[1:]
    if action not in ('start','finish') or mode not in MODES:
        raise RuntimeError('invalid controller action')
    private(ROOT,True)
    digest = code()
    info = PYTHON_REAL.lstat()
    if (PYTHON.resolve(strict=True) != PYTHON_REAL or not stat.S_ISREG(info.st_mode) or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) & 0o022 or sha(PYTHON_REAL) != PYTHON_SHA):
        raise RuntimeError('private interpreter mismatch')
    lock_fd = os.open(ROOT/'controller.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    info = os.fstat(lock_fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('controller lock invalid')
    fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    unit = 'fdec305-v2-'+mode
    intent = ROOT/(mode+'-start-uncertain.json')
    state = show(unit)
    if action == 'start':
        check_previous(mode,digest)
        for name in MODES:
            if os.path.lexists(ROOT/(name+'-start-uncertain.json')):
                raise RuntimeError('prior launch requires reconciliation')
            previous_unit = 'fdec305-v2-'+name
            if show(previous_unit)['LoadState'] != 'not-found':
                raise RuntimeError('existing unit requires reconciliation')
            group = Path('/sys/fs/cgroup/system.slice')/(previous_unit+'.service')
            if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
                raise RuntimeError('other stage still running')
        for path in (artifact(mode), ROOT/(mode+'-terminal.json'), ROOT/(mode+'-unit.stderr')):
            if os.path.lexists(path):
                raise RuntimeError('stage already attempted')
        program = ROOT/('prepare.py' if mode == 'prepare' else 'aggregate.py' if mode == 'aggregate' else 'run.py')
        args = [] if mode in ('prepare','aggregate') else [mode]
        # Execute exactly the verified bytes, avoiding a direct import of
        # unverified target code and any Python bytecode cache.
        bootstrap = r"""import hashlib,json,os,stat,sys
from pathlib import Path
root=Path('/root/fdec305-selected-q8kv-20261206-v2')
def read(path,directory=False):
 i=path.lstat(); kind=stat.S_ISDIR if directory else stat.S_ISREG
 if not kind(i.st_mode) or i.st_uid!=0 or stat.S_IMODE(i.st_mode)&0o077 or path.resolve(strict=True)!=path or (not directory and i.st_nlink!=1): raise RuntimeError('bootstrap path invalid')
 if directory: return None
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 with os.fdopen(fd,'rb') as f:
  x=os.fstat(f.fileno())
  if (x.st_dev,x.st_ino,x.st_nlink,x.st_size)!=(i.st_dev,i.st_ino,1,i.st_size): raise RuntimeError('bootstrap file changed')
  data=f.read(); y=os.fstat(f.fileno())
  if (y.st_dev,y.st_ino,y.st_nlink,y.st_size)!=(x.st_dev,x.st_ino,1,x.st_size): raise RuntimeError('bootstrap read changed')
 return data
read(Path('/root'),True); read(root,True)
m=read(root/'code-sha256.json'); expected=os.environ.get('FDEC305_CODE_SHA','')
if len(expected)!=64 or hashlib.sha256(m).hexdigest()!=expected: raise RuntimeError('bootstrap manifest mismatch')
entries=json.loads(m); name=sys.argv[1]
if name not in ('prepare.py','run.py','aggregate.py') or set(entries)!={'prepare.py','run.py','overlay.py','probe.rs','aggregate.py'}: raise RuntimeError('bootstrap target invalid')
data=read(root/name)
if hashlib.sha256(data).hexdigest()!=entries[name]: raise RuntimeError('bootstrap target changed')
sys.argv=[str(root/name)]+sys.argv[2:]
exec(compile(data,str(root/name),'exec'),{'__name__':'__main__','__file__':str(root/name)})
"""
        cmd = ['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block',
               '--property=RemainAfterExit=yes','--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
               '--property=MemoryMax=9663676416','--property=MemorySwapMax=0','--property=CPUQuota=200%',
               '--property=TasksMax=128','--property=RuntimeMaxSec=5400','--property=LimitCORE=0','--property=UMask=0077',
               '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),
               '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes','--property=StandardInput=null',
               '--property=StandardOutput=null','--property=StandardError=file:'+str(ROOT/(mode+'-unit.stderr')),
               '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','FDEC305_CODE_SHA='+EXPECTED_CODE_SHA,
               str(PYTHON),'-I','-B','-c',bootstrap,program.name,*args]
        save(intent,{'schema':'fdec305-uncertain-start/v1','unit':unit})
        sync_root()
        started = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        if started.returncode != 0:
            raise RuntimeError('launch uncertain; reconcile the same unit')
        print('Started private stage:',mode)
        return
    private(intent)
    if json.loads(intent.read_bytes()).get('unit') != unit:
        raise RuntimeError('launch identity mismatch')
    if tuple(state[k] for k in FIELDS[:6]) != ('loaded','active','exited','success','1','0'):
        if state['LoadState'] == 'not-found':
            print('Private stage not yet observable; reconcile the same unit:',mode)
            return
        if state['LoadState'] == 'loaded' and state['ActiveState'] in ('active','activating'):
            print('Private stage still running:',mode)
            return
        raise RuntimeError('stage failed or launch uncertain; inspect same unit and retained evidence')
    group = Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if state.get('ControlGroup') not in ('','/system.slice/'+unit+'.service'):
        raise RuntimeError('unexpected terminal cgroup')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('terminal cgroup still populated')
    result = artifact(mode)
    private(result)
    if json.loads(result.read_bytes()).get('phase') != 'complete' or code() != digest:
        raise RuntimeError('stage evidence mismatch')
    save(ROOT/(mode+'-terminal.json'), {'schema':'fdec305-terminal/v1','stage':mode,'unit':unit,'phase':'complete',
         'state':state,'artifact_sha256':sha(result),'code_sha256':digest})
    stopped = subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if stopped.returncode != 0:
        raise RuntimeError('finished unit stop failed; reconcile')
    intent.unlink()
    sync_root()
    print('Recorded private terminal stage:',mode)


if __name__ == '__main__':
    main()
