#!/usr/bin/env python3
"""Start and reconcile one gated private diagnostic case at a time."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import time
import zipfile

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
WORK = ROOT / 'diagnostic-build-v1'
ACTIVE = ROOT / 'active-gated-case-v1.json'
BOOTSTRAP_SHA = 'b613a147dc63ef2c84ab62c699978918ee2b8af8fe90218dcfad8269ca7e5a69'
RECOUNT_SHA = '6b32630a7b3492893cb4f5561e586b954fdc561e5fbd789f1314e7f1533de612'
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
CASES = ('selftestgate', '1', '2', '3', '4', '5', '6', '7')
WHEEL = 'fdemailclassifier-0.0.0-cp313-cp313-linux_x86_64.whl'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit, private=True):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & (0o077 if private else 0o022) or path.resolve(strict=True) != path):
        raise RuntimeError('invalid case control file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        data = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(opened) or identity(opened) != identity(after) or len(data) > limit:
        raise RuntimeError('case control file changed')
    return data


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


def service(unit):
    keys = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus',
            'InvocationID', 'MainPID', 'ControlGroup', 'MemoryMax', 'MemorySwapMax',
            'CPUQuotaPerSecUSec', 'TasksMax', 'LimitCORE', 'PrivateNetwork', 'RestrictAddressFamilies', 'MemoryPeak')
    command = ['/usr/bin/systemctl', 'show', unit]
    for key in keys:
        command.extend(('-p', key))
    output = subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15).stdout
    result = dict(line.split('=', 1) for line in output.splitlines())
    if set(result) != set(keys):
        raise RuntimeError('unit properties incomplete')
    return result


def validate_ready(intent, ready, status):
    if (set(intent) != {'schema', 'case', 'nonce'} or intent['schema'] != 'fdec315-case-intent/v1'
            or intent['case'] not in CASES or re.fullmatch('[0-9a-f]{64}', intent['nonce']) is None):
        raise ValueError('invalid intent')
    unit = 'fdec315-case-' + intent['case'] + '-v1.service'
    if (set(ready) != {'schema', 'case', 'nonce', 'pid', 'invocation', 'binding'}
            or ready['schema'] != 'fdec315-case-gate/v1' or ready['case'] != intent['case']
            or ready['nonce'] != intent['nonce'] or type(ready['pid']) is not int or ready['pid'] <= 1
            or not isinstance(ready['invocation'], str) or re.fullmatch('[0-9a-f]{32}', ready['invocation']) is None
            or not isinstance(ready['binding'], dict) or set(ready['binding']) != {'wheel', 'native', 'wrapper', 'ledger'}
            or any(not isinstance(value, str) or re.fullmatch('[0-9a-f]{64}', value) is None
                   for value in ready['binding'].values())):
        raise ValueError('invalid ready record')
    required = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'running',
                'InvocationID': ready['invocation'], 'MainPID': str(ready['pid']),
                'ControlGroup': '/system.slice/' + unit, 'MemoryMax': '9663676416',
                'MemorySwapMax': '0', 'CPUQuotaPerSecUSec': '2s', 'TasksMax': '128',
                'LimitCORE': '0', 'PrivateNetwork': 'yes', 'RestrictAddressFamilies': 'AF_ALG'}
    if any(status.get(key) != value for key, value in required.items()):
        raise ValueError('live unit properties differ')


def installed_binding(case):
    mode = 'default' if case.startswith('deny') else 'private'
    ledger_bytes = read(WORK / 'inspection-v1.json', 16384)
    pin = read(WORK / 'inspection-pin-v1.txt', 128).decode('ascii').strip()
    if sha(ledger_bytes) != pin:
        raise RuntimeError('diagnostic ledger differs')
    ledger = json.loads(ledger_bytes)[mode]
    wheel = WORK / ('wheels-' + mode) / WHEEL
    data = read(wheel, 32 * 1024 * 1024)
    if sha(data) != ledger['wheel_sha256']:
        raise RuntimeError('diagnostic wheel differs')
    import io
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        wrapper_hash = sha(archive.read('fdemailclassifier/__init__.py'))
        native_hash = sha(archive.read(ledger['extension_path']))
    environment = ROOT / ('diag-env-' + mode + '-v1')
    package = environment / 'lib/python3.13/site-packages/fdemailclassifier'
    natives = list(package.glob('_native.*.so'))
    if (len(natives) != 1 or native_hash != ledger['extension_sha256']
            or sha(read(natives[0], 32 * 1024 * 1024, private=False)) != native_hash
            or sha(read(package / '__init__.py', 1024 * 1024, private=False)) != wrapper_hash):
        raise RuntimeError('installed diagnostic package differs')
    return {'wheel': ledger['wheel_sha256'], 'native': native_hash, 'wrapper': wrapper_hash, 'ledger': pin}


def live_process(ready, unit, python, bootstrap, case):
    pid = ready['pid']
    if Path('/proc', str(pid), 'cgroup').read_text(encoding='ascii').strip() != '0::/system.slice/' + unit:
        raise RuntimeError('process cgroup differs')
    group = Path('/sys/fs/cgroup/system.slice') / unit
    if str(pid) not in (group / 'cgroup.procs').read_text(encoding='ascii').split():
        raise RuntimeError('process is absent from cgroup')
    if os.stat('/proc/' + str(pid) + '/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('network namespace differs')
    proc = Path('/proc') / str(pid)
    if ((proc / 'exe').resolve(strict=True) != PYTHON_REAL or python.resolve(strict=True) != PYTHON_REAL
            or sha(PYTHON_REAL.read_bytes()) != PYTHON_SHA
            or (proc / 'cmdline').read_bytes().split(b'\0')[:-1] !=
               [os.fsencode(str(python)), b'-I', b'-B', os.fsencode(str(bootstrap)), os.fsencode(case)]):
        raise RuntimeError('live interpreter differs')
    env = (proc / 'environ').read_bytes().split(b'\0')
    if (b'INVOCATION_ID=' + ready['invocation'].encode('ascii') not in env
            or any(item.startswith((b'LD_PRELOAD=', b'LD_LIBRARY_PATH=', b'PYTHONPATH=', b'PYTHONHOME='))
                   for item in env)):
        raise RuntimeError('live interpreter environment differs')


def verify_completed(case):
    folder = ROOT / ('case-' + case + '-v1')
    intent_bytes = read(folder / 'intent.json', 16384)
    intent = json.loads(intent_bytes)
    ready_bytes = read(folder / 'ready.json', 16384)
    ready = json.loads(ready_bytes)
    start_record = json.loads(read(folder / 'host-start.json', 16384))
    if (read(folder / 'gate.json', 16384) != ready_bytes or intent.get('case') != case
            or start_record.get('nonce') != intent.get('nonce') or start_record.get('pid') != ready.get('pid')
            or start_record.get('invocation') != ready.get('invocation')
            or start_record.get('ready_sha256') != sha(ready_bytes)
            or start_record.get('bootstrap_sha256') != BOOTSTRAP_SHA
            or start_record.get('python_sha256') != PYTHON_SHA or start_record.get('private_network_observed') is not True):
        raise RuntimeError('prior host start differs')
    validate_ready(intent, ready, start_record['status'])
    if ready['binding'] != installed_binding(case):
        raise RuntimeError('prior installed binding differs')
    trace = read(folder / 'trace.log', 16 * 1024 * 1024)
    synthetic = case == 'selftestgate'
    records = b'' if synthetic else read(folder / 'records.jsonl', 2 * 1024 * 1024)
    receipt_bytes = read(folder / 'receipt.json', 16384)
    validate_receipt(intent, ready, ready_bytes, json.loads(receipt_bytes), trace, records, synthetic)
    terminal = json.loads(read(folder / 'host-terminal.json', 16384))
    status = service('fdec315-case-' + case + '-v1.service')
    if (terminal.get('schema') != 'fdec315-host-terminal/v1' or terminal.get('case') != case
            or terminal.get('invocation') != ready['invocation'] or terminal.get('pid') != ready['pid']
            or terminal.get('nonce') != intent['nonce'] or terminal.get('receipt_sha256') != sha(receipt_bytes)
            or terminal.get('trace_sha256') != sha(trace) or terminal.get('records_sha256') != sha(records)
            or terminal.get('status') != status or terminal.get('cgroup_state') not in ('absent', 'empty')
            or any(status.get(key) != value for key, value in
                   {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited', 'Result': 'success',
                    'ExecMainCode': '1', 'ExecMainStatus': '0', 'InvocationID': ready['invocation'],
                    'ControlGroup': ''}.items())):
        raise RuntimeError('prior host terminal differs')
    group = Path('/sys/fs/cgroup/system.slice') / ('fdec315-case-' + case + '-v1.service')
    if group.exists() and dict(line.split() for line in (group / 'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('prior cgroup still populated')
    if synthetic:
        if terminal.get('recount_sha256') is not None:
            raise RuntimeError('synthetic terminal differs')
    else:
        recount_bytes = read(folder / 'recount-v1.json', 1024 * 1024)
        recount = json.loads(recount_bytes)
        if (terminal.get('recount_sha256') != sha(recount_bytes) or recount.get('case') != case
                or recount.get('invocation') != ready['invocation'] or recount.get('records_sha256') != sha(records)
                or recount.get('trace_sha256') != sha(trace) or recount.get('summary', {}).get('inputs') != 24):
            raise RuntimeError('prior recount differs')


def start(case):
    if ACTIVE.exists():
        raise RuntimeError('previous gated case requires reconciliation')
    for other in ('deny1', 'deny2', 'deny4', '1', '2', '3', '4', '5', '6', '7', 'selftestgate'):
        if service('fdec315-case-' + other + '-v1.service')['SubState'] == 'running':
            raise RuntimeError('another case is running')
    bootstrap = ROOT / 'profile_bootstrap_v2.py'
    if sha(read(bootstrap, 1024 * 1024, private=False)) != BOOTSTRAP_SHA:
        raise RuntimeError('published bootstrap differs')
    folder = ROOT / ('case-' + case + '-v1')
    if folder.exists():
        raise RuntimeError('case directory already exists')
    if case != 'selftestgate':
        verify_completed('selftestgate')
        full = ROOT / 'case-7-v1'
        full_count = json.loads(read(full / 'recount-v1.json', 1024 * 1024))
        full_state = service('fdec315-case-7-v1.service')
        if (full_count.get('case') != '7' or full_count.get('invocation') != '73d2d6cc6524478a98aa5856c2843262'
                or full_count.get('summary', {}).get('full_paths') != 24
                or full_count.get('records_sha256') != sha(read(full / 'records.jsonl', 2 * 1024 * 1024))
                or full_count.get('trace_sha256') != sha(read(full / 'trace.log', 16 * 1024 * 1024))
                or any(full_state.get(key) != value for key, value in
                       {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited', 'Result': 'success',
                        'ExecMainCode': '1', 'ExecMainStatus': '0', 'InvocationID': full_count['invocation'],
                        'ControlGroup': ''}.items())):
            raise RuntimeError('full-profile baseline differs')
        for earlier in range(1, int(case)):
            verify_completed(str(earlier))
        for later in range(int(case) + 1, 7):
            if service('fdec315-case-' + str(later) + '-v1.service')['LoadState'] != 'not-found':
                raise RuntimeError('unexpected later case exists')
    for control, invocation in (('deny1', '2110a00bd5f34ab5b45413bac65a746e'),
                                ('deny2', '1948b44ccd6c449a81c2a7bd2515b740'),
                                ('deny4', '47a831326f53407f939899c15681a805')):
        control_folder = ROOT / ('case-' + control + '-v1')
        evidence = json.loads(read(control_folder / 'recount-v1.json', 1024 * 1024))
        state = service('fdec315-case-' + control + '-v1.service')
        if (evidence.get('invocation') != invocation or evidence.get('summary', {}).get('guard_denials') != 1
                or evidence.get('records_sha256') != sha(read(control_folder / 'records.jsonl', 2 * 1024 * 1024))
                or evidence.get('trace_sha256') != sha(read(control_folder / 'trace.log', 16 * 1024 * 1024))
                or any(state.get(key) != value for key, value in
                       {'ActiveState': 'active', 'SubState': 'exited', 'Result': 'success',
                        'ExecMainStatus': '0', 'InvocationID': invocation, 'ControlGroup': ''}.items())):
            raise RuntimeError('guard control evidence differs')
    intent = {'schema': 'fdec315-case-intent/v1', 'case': case, 'nonce': secrets.token_hex(32)}
    save(ACTIVE, canonical(intent))
    folder.mkdir(mode=0o700, exist_ok=False)
    save(folder / 'intent.json', canonical(intent))
    save(folder / 'trace.log', b'')
    unit = 'fdec315-case-' + case + '-v1.service'
    mode = 'default' if case.startswith('deny') else 'private'
    python = ROOT / ('diag-env-' + mode + '-v1/bin/python')
    command = ['/usr/bin/systemd-run', '--unit=' + unit, '--property=RemainAfterExit=yes',
               '--property=MemoryMax=9663676416', '--property=MemorySwapMax=0', '--property=CPUQuota=200%',
               '--property=TasksMax=128', '--property=LimitCORE=0', '--property=UMask=0077',
               '--property=PrivateNetwork=yes', '--property=RestrictAddressFamilies=AF_ALG',
               '--property=NoNewPrivileges=yes', '--property=PrivateTmp=yes', '--property=ProtectSystem=strict',
               '--property=ReadWritePaths=' + str(ROOT), '--property=StandardOutput=null',
               '--property=StandardError=append:' + str(folder / 'trace.log'), '--property=RuntimeMaxSec=1200',
               '--property=UnsetEnvironment=LD_PRELOAD LD_LIBRARY_PATH PYTHONPATH PYTHONHOME',
               '--setenv=PATH=/usr/bin:/bin', '--setenv=LC_ALL=C.UTF-8', str(python), '-I', '-B',
               str(bootstrap), case]
    subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    deadline = time.monotonic() + 50
    while not (folder / 'ready.json').exists():
        if service(unit)['SubState'] != 'running' or time.monotonic() >= deadline:
            raise RuntimeError('case did not reach its live gate')
        time.sleep(0.1)
    ready_bytes = read(folder / 'ready.json', 16384)
    ready = json.loads(ready_bytes)
    status = service(unit)
    validate_ready(intent, ready, status)
    live_process(ready, unit, python, bootstrap, case)
    if ready['binding'] != installed_binding(case):
        raise RuntimeError('live case binding changed')
    validate_ready(intent, ready, service(unit))
    start_record = {'schema': 'fdec315-host-start/v1', 'case': case, 'nonce': intent['nonce'],
                    'pid': ready['pid'], 'invocation': ready['invocation'], 'ready_sha256': sha(ready_bytes),
                    'bootstrap_sha256': BOOTSTRAP_SHA, 'status': status, 'private_network_observed': True,
                    'python_sha256': PYTHON_SHA}
    save(folder / 'host-start.json', canonical(start_record))
    save(folder / 'gate.json', ready_bytes)
    print('Gated case started:', case)


def validate_receipt(intent, ready, ready_bytes, receipt, trace, records, synthetic):
    expected = {'schema': 'fdec315-case-receipt/v1', 'case': intent['case'], 'nonce': intent['nonce'],
                'pid': ready['pid'], 'invocation': ready['invocation'], 'binding': ready['binding'],
                'gate_sha256': sha(ready_bytes), 'trace_sha256': sha(trace),
                'records_sha256': sha(records), 'synthetic': synthetic}
    if receipt != expected:
        raise ValueError('case receipt differs')


def finish(case):
    active_bytes = read(ACTIVE, 16384)
    intent = json.loads(active_bytes)
    if intent.get('case') != case:
        raise RuntimeError('another case requires reconciliation')
    folder = ROOT / ('case-' + case + '-v1')
    ready_bytes = read(folder / 'ready.json', 16384)
    if read(folder / 'gate.json', 16384) != ready_bytes or read(folder / 'intent.json', 16384) != active_bytes:
        raise RuntimeError('case gate changed')
    ready = json.loads(ready_bytes)
    start_record = json.loads(read(folder / 'host-start.json', 16384))
    if (start_record.get('nonce') != intent['nonce'] or start_record.get('invocation') != ready['invocation']
            or start_record.get('pid') != ready['pid'] or start_record.get('ready_sha256') != sha(ready_bytes)
            or start_record.get('bootstrap_sha256') != BOOTSTRAP_SHA
            or start_record.get('python_sha256') != PYTHON_SHA or start_record.get('private_network_observed') is not True):
        raise RuntimeError('host start record differs')
    validate_ready(intent, ready, start_record['status'])
    unit = 'fdec315-case-' + case + '-v1.service'
    status = service(unit)
    if (status['LoadState'] != 'loaded' or status['ActiveState'] != 'active' or status['SubState'] != 'exited'
            or status['Result'] != 'success' or status['ExecMainCode'] != '1' or status['ExecMainStatus'] != '0'
            or status['InvocationID'] != ready['invocation'] or status['ControlGroup'] != ''):
        raise RuntimeError('case has not completed successfully')
    group = Path('/sys/fs/cgroup/system.slice') / unit
    if group.exists() and dict(line.split() for line in (group / 'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('case cgroup still populated')
    trace = read(folder / 'trace.log', 16 * 1024 * 1024)
    synthetic = case == 'selftestgate'
    records = b'' if synthetic else read(folder / 'records.jsonl', 2 * 1024 * 1024)
    receipt_bytes = read(folder / 'receipt.json', 16384)
    validate_receipt(intent, ready, ready_bytes, json.loads(receipt_bytes), trace, records, synthetic)
    if service(unit) != status or read(folder / 'trace.log', 16 * 1024 * 1024) != trace:
        raise RuntimeError('case changed during reconciliation')
    if sha(PYTHON_REAL.read_bytes()) != PYTHON_SHA:
        raise RuntimeError('interpreter changed')
    recount_sha = None
    if not synthetic:
        recount = ROOT / 'case_recount_v2.py'
        if sha(read(recount, 1024 * 1024, private=False)) != RECOUNT_SHA:
            raise RuntimeError('case recount differs')
        python = ROOT / 'diag-env-private-v1/bin/python'
        recount_path = folder / 'recount-v1.json'
        if not recount_path.exists():
            subprocess.run([str(python), '-I', '-B', str(recount), case, ready['invocation']],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        recount_bytes = read(recount_path, 1024 * 1024)
        counted = json.loads(recount_bytes)
        if (counted.get('case') != case or counted.get('invocation') != ready['invocation']
                or counted.get('records_sha256') != sha(records) or counted.get('trace_sha256') != sha(trace)
                or counted.get('summary', {}).get('inputs') != 24):
            raise RuntimeError('case recount differs')
        recount_sha = sha(recount_bytes)
    result = {'schema': 'fdec315-host-terminal/v1', 'case': case, 'invocation': ready['invocation'],
              'pid': ready['pid'], 'nonce': intent['nonce'], 'receipt_sha256': sha(receipt_bytes),
              'trace_sha256': sha(trace), 'records_sha256': sha(records), 'recount_sha256': recount_sha,
              'status': status, 'cgroup_state': 'empty' if group.exists() else 'absent'}
    terminal = folder / 'host-terminal.json'
    if terminal.exists():
        if read(terminal, 16384) != canonical(result):
            raise RuntimeError('existing host terminal differs')
    else:
        save(terminal, canonical(result))
    if read(ACTIVE, 16384) != active_bytes:
        raise RuntimeError('active case changed')
    ACTIVE.unlink()
    directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    print('Gated case reconciled:', case)


def main():
    if (os.geteuid() != 0 or len(sys.argv) != 3 or sys.argv[1] not in ('start', 'finish')
            or sys.argv[2] not in CASES):
        raise RuntimeError('invalid case control request')
    info = ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
        raise RuntimeError('invalid private case root')
    (start if sys.argv[1] == 'start' else finish)(sys.argv[2])


if __name__ == '__main__':
    main()
