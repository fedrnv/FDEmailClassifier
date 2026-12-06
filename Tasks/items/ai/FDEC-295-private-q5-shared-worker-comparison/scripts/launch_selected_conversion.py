#!/usr/bin/env python3
"""Start the single selected Q5 conversion once and bind its terminal state."""
import fcntl
import hashlib
import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec295-q5-worker-20261206')
SCRIPT_SHA = 'd086aa46e77797e29d77478fde21fa6a5781d72647712a914cf4696f91cf6f6f'
PYTHON = Path('/root/fdec267-quantization-20261205/venv/bin/python')
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
UNIT = 'fdec295-convert-selected-v1'
FIELDS = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def private(path,directory=False):
    info = path.lstat(); kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
            or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
        raise RuntimeError('invalid private object')

def save(path,data):
    fd = os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(data,file,sort_keys=True,separators=(',',':')); file.flush(); os.fsync(file.fileno())

def sync_root():
    fd = os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try: os.fsync(fd)
    finally: os.close(fd)

def show():
    result = subprocess.run(['/usr/bin/systemctl','show',UNIT+'.service','--no-pager'] +
        ['--property='+field for field in FIELDS],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,text=True,timeout=30)
    fields = {}
    for line in result.stdout.splitlines():
        key,sep,value = line.partition('=')
        if not sep or key in fields: raise RuntimeError('ambiguous unit status')
        fields[key] = value
    if result.returncode not in (0,4) or set(fields) != set(FIELDS): raise RuntimeError('unit status unavailable')
    return fields

def empty_group():
    path = Path('/sys/fs/cgroup/system.slice')/(UNIT+'.service')
    if path.exists() and dict(line.split() for line in (path/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('unit cgroup populated')

def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or sys.argv[1:]: raise RuntimeError('invalid controller')
    private(ROOT,True); script = ROOT/'convert_selected.py'; private(script)
    if sha(script) != SCRIPT_SHA: raise RuntimeError('converter changed')
    info = PYTHON_REAL.lstat()
    if (PYTHON.resolve(strict=True) != PYTHON_REAL or not stat.S_ISREG(info.st_mode) or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) & 0o022 or sha(PYTHON_REAL) != PYTHON_SHA):
        raise RuntimeError('interpreter changed')
    fd = os.open(ROOT/'selected-conversion.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid controller lock')
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if show()['LoadState'] != 'not-found': raise RuntimeError('existing unit requires reconciliation')
    empty_group()
    for name in ('selected-v1-conversion.json','selected-v1-q5.gguf','selected-v1-quantizer.log','selected-v1-conversion-terminal.json',
                 'selected-v1-conversion-uncertain.json','selected-convert-unit.stderr'):
        if os.path.lexists(ROOT/name): raise RuntimeError('existing attempt requires reconciliation')
    command = ['/usr/bin/systemd-run','--unit='+UNIT,'--quiet','--no-block','--property=RemainAfterExit=yes',
        '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
        '--property=MemoryMax=9663676416','--property=MemorySwapMax=0','--property=CPUQuota=200%',
        '--property=TasksMax=128','--property=RuntimeMaxSec=1200','--property=LimitCORE=0','--property=UMask=0077',
        '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),'--property=NoNewPrivileges=yes',
        '--property=PrivateTmp=yes','--property=StandardInput=null','--property=StandardOutput=null',
        '--property=StandardError=file:'+str(ROOT/'selected-convert-unit.stderr'),'/usr/bin/env','-i',
        'PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',str(PYTHON),'-I','-B',str(script)]
    intent = ROOT/'selected-v1-conversion-uncertain.json'
    save(intent,{'schema':'fdec295-uncertain-start/v1','unit':UNIT,'converter_sha256':SCRIPT_SHA}); sync_root()
    started = subprocess.run(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if started.returncode != 0: raise RuntimeError('start uncertain; reconcile before retry')
    deadline = time.monotonic()+1230; appearance = time.monotonic()+30; observed = False
    while True:
        state = show()
        if tuple(state[k] for k in FIELDS[:6]) == ('loaded','active','exited','success','1','0'): break
        if state['LoadState'] == 'loaded' and state['ActiveState'] in ('activating','active','failed'): observed = True
        if not observed and time.monotonic() >= appearance: raise RuntimeError('start requires reconciliation')
        if (observed and state['ActiveState'] in ('failed','inactive')) or time.monotonic() >= deadline:
            raise RuntimeError('conversion failed or status unavailable; reconcile')
        time.sleep(2)
    if state['ControlGroup'] not in ('','/system.slice/'+UNIT+'.service'): raise RuntimeError('unexpected cgroup')
    empty_group()
    report = ROOT/'selected-v1-conversion.json'; candidate = ROOT/'selected-v1-q5.gguf'
    log = ROOT/'selected-v1-quantizer.log'; gate = ROOT/'technical_gate.py'
    for path in (report,candidate,log,gate): private(path)
    record = json.loads(report.read_bytes())
    if (record.get('schema') != 'fdec295-selected-conversion/v1' or record.get('phase') != 'complete'
            or record.get('mode') != 'selected-v1' or record.get('format') != 'Q5_K_M'
            or record.get('real_mail') is not False or record.get('pruning') is not False
            or record.get('importance_matrix') is not False or record.get('candidate_sha256') != sha(candidate)
            or record.get('candidate_bytes') != candidate.stat().st_size or record.get('log_sha256') != sha(log)
            or not isinstance(record.get('technical_gate'),dict) or sha(script) != SCRIPT_SHA):
        raise RuntimeError('selected conversion proof mismatch')
    save(ROOT/'selected-v1-conversion-terminal.json',{'schema':'fdec295-selected-conversion-terminal/v1',
        'phase':'complete','unit':UNIT,'state':state,'converter_sha256':SCRIPT_SHA,
        'controller_sha256':sha(Path(__file__)),'report_sha256':sha(report),'candidate_sha256':sha(candidate),
        'technical_gate_sha256':sha(gate)})
    stopped = subprocess.run(['/usr/bin/systemctl','stop',UNIT+'.service'],stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if stopped.returncode != 0: raise RuntimeError('terminal unit stop failed')
    intent.unlink(); sync_root()
    print('Recorded isolated selected conversion.')

if __name__ == '__main__': main()
