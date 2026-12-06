#!/usr/bin/env python3
"""Start the single technical-v2 conversion once and retain terminal proof."""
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
CONVERTER_SHA = '3ac2930f6832f552670d500c0f9771ce73dbea06bb30099caffbeb4c7b657fdf'
PYTHON = Path('/root/fdec267-quantization-20261205/venv/bin/python')
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
UNIT = 'fdec295-convert-technical-v2'
FIELDS = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def private(path, directory=False):
    info = path.lstat(); kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
            or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
        raise RuntimeError('invalid private object')

def save(path, data):
    fd = os.open(path, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(data,file,sort_keys=True,separators=(',',':')); file.flush(); os.fsync(file.fileno())

def sync_root():
    fd = os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try: os.fsync(fd)
    finally: os.close(fd)

def show(unit=UNIT):
    result = subprocess.run(['/usr/bin/systemctl','show',unit+'.service','--no-pager'] +
                            ['--property='+field for field in FIELDS],stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
    fields = {}
    for line in result.stdout.splitlines():
        key, sep, value = line.partition('=')
        if not sep or key in fields: raise RuntimeError('ambiguous unit status')
        fields[key] = value
    if result.returncode not in (0,4) or set(fields) != set(FIELDS): raise RuntimeError('unit status unavailable')
    return fields

def empty_group():
    path = Path('/sys/fs/cgroup/system.slice')/(UNIT+'.service')
    if path.exists():
        events = dict(line.split() for line in (path/'cgroup.events').read_text().splitlines())
        if events.get('populated') != '0': raise RuntimeError('unit cgroup still populated')

def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or sys.argv[1:]: raise RuntimeError('invalid controller')
    private(ROOT,True); script = ROOT/'convert_v2.py'; private(script)
    failed = ROOT/'technical-conversion-failure-v2.json'; private(failed)
    failure = json.loads(failed.read_bytes())
    if (failure.get('schema') != 'fdec295-reconciliation/v2'
            or failure.get('phase') != 'reconciled_failed_before_quantizer'
            or failure.get('candidate_created') is not False
            or failure.get('unit') != 'fdec295-convert-technical.service'):
        raise RuntimeError('first attempt not reconciled')
    names = ('technical-conversion-failure-v1.json','technical-conversion-uncertain.json',
             'technical-convert-unit.stderr','convert.py','launch_technical_conversion.py')
    if set(failure.get('inputs_sha256',{})) != set(names): raise RuntimeError('incomplete reconciliation proof')
    for name in names:
        path = ROOT/name; private(path)
        if sha(path) != failure['inputs_sha256'][name]: raise RuntimeError('reconciliation input changed')
    old_state = show('fdec295-convert-technical')
    if (old_state != failure.get('state')
            or tuple(old_state[k] for k in FIELDS[:6]) != ('loaded','failed','failed','exit-code','1','1')
            or old_state['ControlGroup'] not in ('','/system.slice/fdec295-convert-technical.service')):
        raise RuntimeError('first attempt state changed')
    if any(os.path.lexists(ROOT/name) for name in ('technical-q5.gguf','technical-quantizer.log','technical-conversion.json')):
        raise RuntimeError('first attempt output requires reconciliation')
    old_unit = '/sys/fs/cgroup/system.slice/fdec295-convert-technical.service'
    old = Path(old_unit)
    if old.exists() and dict(line.split() for line in (old/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('first attempt still running')
    if sha(script) != CONVERTER_SHA: raise RuntimeError('converter changed')
    info = PYTHON_REAL.lstat()
    if (PYTHON.resolve(strict=True) != PYTHON_REAL or not stat.S_ISREG(info.st_mode) or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) & 0o022 or sha(PYTHON_REAL) != PYTHON_SHA):
        raise RuntimeError('interpreter changed')
    fd = os.open(ROOT/'technical-v2-convert.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid controller lock')
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if show()['LoadState'] != 'not-found': raise RuntimeError('existing unit requires reconciliation')
    empty_group()
    for name in ('technical-v2-q5.gguf','technical-v2-quantizer.log','technical-v2-conversion.json',
                 'technical-v2-conversion-terminal.json','technical-v2-conversion-uncertain.json','technical-v2-convert-unit.stderr'):
        if os.path.lexists(ROOT/name): raise RuntimeError('existing attempt requires reconciliation')
    command = ['/usr/bin/systemd-run','--unit='+UNIT,'--quiet','--no-block','--property=RemainAfterExit=yes',
        '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
        '--property=MemoryMax=9663676416','--property=MemorySwapMax=0','--property=CPUQuota=200%',
        '--property=TasksMax=128','--property=RuntimeMaxSec=1200','--property=LimitCORE=0','--property=UMask=0077',
        '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),'--property=NoNewPrivileges=yes',
        '--property=PrivateTmp=yes','--property=StandardInput=null','--property=StandardOutput=null',
        '--property=StandardError=file:'+str(ROOT/'technical-v2-convert-unit.stderr'),'/usr/bin/env','-i',
        'PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',str(PYTHON),'-I','-B',str(script),'technical-v2']
    intent = ROOT/'technical-v2-conversion-uncertain.json'
    save(intent,{'schema':'fdec295-uncertain-start/v1','unit':UNIT,'converter_sha256':CONVERTER_SHA}); sync_root()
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
    report = ROOT/'technical-v2-conversion.json'; candidate = ROOT/'technical-v2-q5.gguf'; log = ROOT/'technical-v2-quantizer.log'
    for path in (report,candidate,log): private(path)
    record = json.loads(report.read_bytes())
    if (record.get('schema') != 'fdec295-conversion/v1' or record.get('phase') != 'complete'
            or record.get('mode') != 'technical-v2' or record.get('format') != 'Q5_K_M'
            or record.get('importance_matrix') is not False or record.get('pruning') is not False
            or record.get('real_mail') is not False or record.get('candidate_sha256') != sha(candidate)
            or record.get('candidate_bytes') != candidate.stat().st_size or record.get('log_sha256') != sha(log)
            or sha(script) != CONVERTER_SHA):
        raise RuntimeError('conversion proof mismatch')
    save(ROOT/'technical-v2-conversion-terminal.json',{'schema':'fdec295-conversion-terminal/v1',
        'phase':'complete','unit':UNIT,'state':state,'converter_sha256':CONVERTER_SHA,
        'controller_sha256':sha(Path(__file__)),'report_sha256':sha(report),'candidate_sha256':sha(candidate)})
    stopped = subprocess.run(['/usr/bin/systemctl','stop',UNIT+'.service'],stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if stopped.returncode != 0: raise RuntimeError('terminal unit stop failed')
    intent.unlink(); sync_root()
    print('Recorded isolated technical-v2 conversion.')

if __name__ == '__main__': main()
