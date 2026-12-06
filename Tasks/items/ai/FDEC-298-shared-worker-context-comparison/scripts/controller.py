#!/usr/bin/env python3
"""Start one isolated stage once and record its observed terminal state."""
import fcntl
import hashlib
import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec298-context-20261206-v3')
PYTHON = Path('/root/fdec267-quantization-20261205/venv/bin/python')
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
MODES = ('prepare','build','default','baseline','small')
FIELDS = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def private(path, directory=False):
    info = path.lstat()
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise RuntimeError('invalid controller object')
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid controller object permissions')
    if not directory and info.st_nlink != 1:
        raise RuntimeError('linked controller object')


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(data, file, sort_keys=True, separators=(',', ':'))
        file.flush()
        os.fsync(file.fileno())


def sync_root():
    fd = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def show(unit):
    result = subprocess.run(['/usr/bin/systemctl','show',unit+'.service','--no-pager'] +
                            ['--property='+field for field in FIELDS], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
    fields = {}
    for line in result.stdout.splitlines():
        key, sep, value = line.partition('=')
        if not sep or key in fields:
            raise RuntimeError('ambiguous unit status')
        fields[key] = value
    if result.returncode not in (0,4) or set(fields) != set(FIELDS):
        raise RuntimeError('unit status unavailable')
    return fields


def artifact(mode):
    return ROOT/('preparation.json' if mode == 'prepare' else
                 'build-attestation.json' if mode == 'build' else mode+'-case.json')


def verify_code():
    manifest = ROOT/'code-sha256.json'
    private(manifest)
    entries = json.loads(manifest.read_bytes())
    if set(entries) != {'controller.py','private_prepare.py','private_run.py','overlay.py','boundary_probe.rs','route_probe.rs'}:
        raise RuntimeError('unexpected code manifest')
    for name, digest in entries.items():
        path = ROOT/name
        private(path)
        if sha(path) != digest:
            raise RuntimeError('diagnostic code changed')
    private(ROOT/'private_prepare.sha256')
    if (ROOT/'private_prepare.sha256').read_text('ascii').strip() != entries['private_prepare.py']:
        raise RuntimeError('preparation helper binding changed')
    return sha(manifest)


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or len(sys.argv) != 2 or sys.argv[1] not in MODES:
        raise RuntimeError('invalid stage request')
    mode = sys.argv[1]
    private(ROOT, True)
    code = verify_code()
    info = PYTHON_REAL.lstat()
    if (PYTHON.resolve(strict=True) != PYTHON_REAL or not stat.S_ISREG(info.st_mode) or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) & 0o022 or sha(PYTHON_REAL) != PYTHON_SHA):
        raise RuntimeError('private interpreter mismatch')
    lock_fd = os.open(ROOT/'controller.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    info = os.fstat(lock_fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid controller lock')
    fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    for name in MODES:
        if os.path.lexists(ROOT/(name+'-start-uncertain.json')):
            raise RuntimeError('uncertain start requires reconciliation')
        unit = 'fdec298v3-'+name
        if show(unit)['LoadState'] != 'not-found':
            raise RuntimeError('existing unit requires reconciliation')
        group = Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
        if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
            raise RuntimeError('existing cgroup requires reconciliation')
    for earlier in MODES[:MODES.index(mode)]:
        proof, result = ROOT/(earlier+'-terminal.json'), artifact(earlier)
        private(proof)
        private(result)
        record = json.loads(proof.read_bytes())
        state = record.get('state', {})
        expected_group = '/system.slice/fdec298v3-'+earlier+'.service'
        if (record.get('schema') != 'fdec298-terminal/v1' or record.get('phase') != 'complete'
                or record.get('mode') != earlier or record.get('unit') != 'fdec298v3-'+earlier
                or record.get('artifact_sha256') != sha(result) or record.get('code_sha256') != code
                or tuple(state.get(k) for k in FIELDS[:6]) != ('loaded','active','exited','success','1','0')
                or state.get('ControlGroup') not in ('',expected_group)):
            raise RuntimeError('earlier stage proof changed')
    for path in (artifact(mode), ROOT/(mode+'-terminal.json'), ROOT/(mode+'-unit.stderr')):
        if os.path.lexists(path):
            raise RuntimeError('stage already attempted')
    unit = 'fdec298v3-'+mode
    program = ROOT/('private_prepare.py' if mode == 'prepare' else 'private_run.py')
    arguments = [] if mode == 'prepare' else [mode]
    command = ['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block',
        '--property=RemainAfterExit=yes','--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
        '--property=MemoryMax=9663676416','--property=MemorySwapMax=0','--property=CPUQuota=200%',
        '--property=TasksMax=128','--property=RuntimeMaxSec=5400','--property=LimitCORE=0','--property=UMask=0077',
        '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),
        '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes','--property=StandardInput=null',
        '--property=StandardOutput=null','--property=StandardError=file:'+str(ROOT/(mode+'-unit.stderr')),
        '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',str(PYTHON),'-I','-B',str(program),*arguments]
    intent = ROOT/(mode+'-start-uncertain.json')
    save(intent, {'schema':'fdec298-uncertain-start/v1','unit':unit})
    sync_root()
    started = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if started.returncode != 0:
        raise RuntimeError('start uncertain; reconcile before retry')
    deadline, appearance, observed = time.monotonic()+5430, time.monotonic()+30, False
    while True:
        state = show(unit)
        if tuple(state[k] for k in FIELDS[:6]) == ('loaded','active','exited','success','1','0'):
            break
        if state['LoadState'] == 'loaded' and state['ActiveState'] in ('activating','active','failed'):
            observed = True
        if not observed and time.monotonic() >= appearance:
            raise RuntimeError('start requires reconciliation')
        if (observed and state['ActiveState'] in ('failed','inactive')) or time.monotonic() >= deadline:
            raise RuntimeError('stage failed or terminal status unavailable; reconcile')
        time.sleep(2)
    group = Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if state.get('ControlGroup') not in ('','/system.slice/'+unit+'.service'):
        raise RuntimeError('unexpected terminal cgroup')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('terminal cgroup not empty')
    result = artifact(mode)
    private(result)
    if json.loads(result.read_bytes()).get('phase') != 'complete' or verify_code() != code:
        raise RuntimeError('stage evidence mismatch')
    save(ROOT/(mode+'-terminal.json'), {'schema':'fdec298-terminal/v1','mode':mode,'unit':unit,'phase':'complete',
         'state':state,'artifact_sha256':sha(result),'code_sha256':code})
    stopped = subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'], stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if stopped.returncode != 0:
        raise RuntimeError('completed unit stop failed')
    intent.unlink()
    sync_root()
    print('Recorded isolated terminal stage:', mode)


if __name__ == '__main__':
    main()
