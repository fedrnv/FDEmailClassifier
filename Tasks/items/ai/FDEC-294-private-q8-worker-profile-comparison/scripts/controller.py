#!/usr/bin/env python3
"""Start one isolated case once and durably record its terminal state."""
import fcntl
import hashlib
import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec294-q8-worker-20261206')
RUNNER = ROOT/'run_case.py'
RUNNER_SHA = '774067e5885bc730660624fea58f89480ab9f5cca93a3478f6112280ca02b79d'
PYTHON = Path('/root/fdec267-quantization-20261205/venv/bin/python')
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
FIELDS = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file, 'sha256').hexdigest()

def private(path, directory=False):
    info = path.lstat(); kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid private controller object')
    if not directory and info.st_nlink != 1: raise RuntimeError('linked controller object')

def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(data, file, sort_keys=True, separators=(',', ':')); file.flush(); os.fsync(file.fileno())

def sync_root():
    fd = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try: os.fsync(fd)
    finally: os.close(fd)

def show(unit):
    result = subprocess.run(['/usr/bin/systemctl','show',unit+'.service','--no-pager'] +
                            ['--property='+field for field in FIELDS], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
    fields = {}
    for line in result.stdout.splitlines():
        key, sep, value = line.partition('=')
        if not sep or key in fields: raise RuntimeError('ambiguous unit status')
        fields[key] = value
    if result.returncode not in (0,4) or set(fields) != set(FIELDS): raise RuntimeError('unit status unavailable')
    return fields

def reconcile_empty(unit):
    if show(unit)['LoadState'] != 'not-found': raise RuntimeError('existing unit requires reconciliation')
    group = Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if group.exists():
        events = dict(line.split() for line in (group/'cgroup.events').read_text().splitlines())
        if events.get('populated') != '0': raise RuntimeError('existing cgroup requires reconciliation')

def require_prior(mask):
    if mask == 0: return
    previous = 'default' if mask == 1 else f'profile-{mask-1}'
    terminal = ROOT/(previous+'-terminal.json'); case = ROOT/(previous+'-case.json'); output = ROOT/(previous+'.jsonl')
    for path in (terminal, case, output): private(path)
    proof = json.loads(terminal.read_bytes()); report = json.loads(case.read_bytes())
    if (proof.get('schema') != 'fdec294-terminal/v1' or proof.get('phase') != 'complete'
            or proof.get('unit') != 'fdec294-case-'+previous or proof.get('runner_sha256') != RUNNER_SHA
            or proof.get('case_sha256') != sha(case) or proof.get('output_sha256') != sha(output)
            or proof.get('build_attestation_sha256') != sha(ROOT/'build-attestation.json')
            or report.get('build_attestation_sha256') != proof.get('build_attestation_sha256')
            or report.get('phase') != 'complete' or report.get('output_sha256') != sha(output)):
        raise RuntimeError('previous case proof missing or changed')
    if previous == 'default':
        lines = [json.loads(line) for line in output.read_bytes().splitlines()]
        if len(lines) != 3 or lines[1].get('outcome') != 'error' or lines[1].get('error') != 'ClassificationFailed' or lines[1].get('native_decode_calls') != 0:
            raise RuntimeError('default control did not deny')

def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or len(sys.argv) != 2 or sys.argv[1] not in tuple(str(i) for i in range(8)):
        raise RuntimeError('invalid controller request')
    mask = int(sys.argv[1]); mode = 'default' if mask == 0 else f'profile-{mask}'
    unit = 'fdec294-case-'+mode
    private(ROOT, True); private(RUNNER)
    if sha(RUNNER) != RUNNER_SHA: raise RuntimeError('runner changed')
    real = PYTHON_REAL.lstat()
    if PYTHON.resolve(strict=True) != PYTHON_REAL or not stat.S_ISREG(real.st_mode) or real.st_uid != 0 or stat.S_IMODE(real.st_mode) & 0o022 or sha(PYTHON_REAL) != PYTHON_SHA:
        raise RuntimeError('private interpreter mismatch')
    lock_fd = os.open(ROOT/'case.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    info = os.fstat(lock_fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid case lock')
    fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    for index in range(8):
        name = 'default' if index == 0 else f'profile-{index}'
        if os.path.lexists(ROOT/(name+'-start-uncertain.json')): raise RuntimeError('uncertain start requires reconciliation')
        reconcile_empty('fdec294-case-'+name)
    require_prior(mask)
    for suffix in ('.jsonl','-case.json','-stdout.log','-stderr.log','-terminal.json','-unit.stderr'):
        if os.path.lexists(ROOT/(mode+suffix)): raise RuntimeError('case already attempted')
    command = ['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block',
        '--property=RemainAfterExit=yes','--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
        '--property=MemoryMax=9663676416','--property=MemorySwapMax=0','--property=CPUQuota=200%',
        '--property=TasksMax=128','--property=RuntimeMaxSec=3600','--property=LimitCORE=0','--property=UMask=0077',
        '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),
        '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes','--property=StandardInput=null',
        '--property=StandardOutput=null','--property=StandardError=file:'+str(ROOT/(mode+'-unit.stderr')),
        '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',str(PYTHON),'-I','-B',str(RUNNER),str(mask)]
    intent = ROOT/(mode+'-start-uncertain.json')
    save(intent, {'schema':'fdec294-uncertain-start/v1','unit':unit}); sync_root()
    started = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if started.returncode != 0: raise RuntimeError('start uncertain; reconcile before retry')
    deadline = time.monotonic()+3630; appearance = time.monotonic()+30; observed = False
    while True:
        state = show(unit)
        if tuple(state[k] for k in FIELDS[:6]) == ('loaded','active','exited','success','1','0'): break
        if state['LoadState'] == 'loaded' and state['ActiveState'] in ('activating','active','failed'): observed = True
        if not observed and time.monotonic() >= appearance: raise RuntimeError('start requires reconciliation')
        if (observed and state['ActiveState'] in ('failed','inactive')) or time.monotonic() >= deadline:
            raise RuntimeError('case failed or terminal status unavailable; reconcile')
        time.sleep(2)
    expected = '/system.slice/'+unit+'.service'
    if state['ControlGroup'] not in ('',expected): raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup')/expected.lstrip('/')
    if group.exists():
        events = dict(line.split() for line in (group/'cgroup.events').read_text().splitlines())
        if events.get('populated') != '0': raise RuntimeError('terminal cgroup not empty')
    case = ROOT/(mode+'-case.json'); output = ROOT/(mode+'.jsonl')
    for path in (case, output): private(path)
    if sha(RUNNER) != RUNNER_SHA: raise RuntimeError('runner changed after case')
    record = json.loads(case.read_bytes())
    build_path = ROOT/'build-attestation.json'; private(build_path)
    if (record.get('phase') != 'complete' or record.get('mode') != mode or record.get('output_sha256') != sha(output)
            or record.get('build_attestation_sha256') != sha(build_path)):
        raise RuntimeError('terminal proof mismatch')
    save(ROOT/(mode+'-terminal.json'), {'schema':'fdec294-terminal/v1','unit':unit,'phase':'complete',
         'state':state,'case_sha256':sha(case),'output_sha256':sha(output),'runner_sha256':RUNNER_SHA,
         'build_attestation_sha256':sha(build_path)})
    stopped = subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'], stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if stopped.returncode != 0: raise RuntimeError('completed unit stop failed')
    intent.unlink(); sync_root()
    print('Recorded isolated terminal case:', mode)

if __name__ == '__main__': main()
