#!/usr/bin/env python3
"""Start and reconcile one gated private diagnostic case at a time."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import time
import types
import zipfile

ROOT = Path('/root/fdec316-single-vcpu-q5-20261207')
ENV_ROOT = Path('/root/fdec315-selected-q5-python-20261207')
WORK = ENV_ROOT / 'diagnostic-build-v1'
ACTIVE = ROOT / 'active-gated-case-v1.json'
BOOTSTRAP_SHA = '04d18f42e4e69b9538db9bd121293eb6748e4f027e001616344b3a59da85d94a'
RECOUNT_SHA = '7d212f5ea34ec2fd382c31d0d3e93e3f95769845294b75c0aa8104582708604d'
TRACE_SHA = 'f760b102bf8df70456e4c9c54801859b214b6223a1b83e6915949ab39bcf9437'
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
CASES = ('selftestgate', 'deny1', 'short7', 'short5', 'long7')
EXPECTED = {'deny1': 1, 'short7': 24, 'short5': 24, 'long7': 1}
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
            'CPUQuotaPerSecUSec', 'TasksMax', 'LimitCORE', 'PrivateNetwork', 'RestrictAddressFamilies',
            'MemoryPeak', 'CPUUsageNSec')
    command = ['/usr/bin/systemctl', 'show', unit]
    for key in keys:
        command.extend(('-p', key))
    output = subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15).stdout
    result = dict(line.split('=', 1) for line in output.splitlines())
    if set(result) != set(keys):
        raise RuntimeError('unit properties incomplete')
    return result


def validate_quiescent(status):
    absent = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead',
              'ControlGroup': '', 'InvocationID': ''}
    complete = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0', 'ControlGroup': ''}
    if all(status.get(key) == value for key, value in absent.items()):
        return
    if all(status.get(key) == value for key, value in complete.items()) and re.fullmatch(
            '[0-9a-f]{32}', status.get('InvocationID', '')) is not None:
        return
    raise RuntimeError('case unit is not quiescent')


def assert_empty_group(group):
    if group.exists():
        fields = dict(line.split() for line in (group / 'cgroup.events').read_text(encoding='ascii').splitlines())
        if fields.get('populated') != '0':
            raise RuntimeError('case cgroup still populated')


def check_quiescent(unit):
    validate_quiescent(service(unit))
    assert_empty_group(Path('/sys/fs/cgroup/system.slice') / unit)


def validate_ready(intent, ready, status):
    if (set(intent) != {'schema', 'case', 'nonce'} or intent['schema'] != 'fdec316-case-intent/v1'
            or intent['case'] not in CASES or re.fullmatch('[0-9a-f]{64}', intent['nonce']) is None):
        raise ValueError('invalid intent')
    unit = 'fdec316-case-' + intent['case'] + '-v1.service'
    if (set(ready) != {'schema', 'case', 'nonce', 'pid', 'invocation', 'binding'}
            or ready['schema'] != 'fdec316-case-gate/v1' or ready['case'] != intent['case']
            or ready['nonce'] != intent['nonce'] or type(ready['pid']) is not int or ready['pid'] <= 1
            or not isinstance(ready['invocation'], str) or re.fullmatch('[0-9a-f]{32}', ready['invocation']) is None
            or not isinstance(ready['binding'], dict) or set(ready['binding']) != {'wheel', 'native', 'wrapper', 'ledger'}
            or any(not isinstance(value, str) or re.fullmatch('[0-9a-f]{64}', value) is None
                   for value in ready['binding'].values())):
        raise ValueError('invalid ready record')
    required = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'running',
                'InvocationID': ready['invocation'], 'MainPID': str(ready['pid']),
                'ControlGroup': '/system.slice/' + unit, 'MemoryMax': '3221225472',
                'MemorySwapMax': '0', 'CPUQuotaPerSecUSec': '1s', 'TasksMax': '128',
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
    environment = ENV_ROOT / ('diag-env-' + mode + '-v1')
    package = environment / 'lib/python3.13/site-packages/fdemailclassifier'
    natives = list(package.glob('_native.*.so'))
    if (len(natives) != 1 or native_hash != ledger['extension_sha256']
            or sha(read(natives[0], 32 * 1024 * 1024, private=False)) != native_hash
            or sha(read(package / '__init__.py', 1024 * 1024, private=False)) != wrapper_hash):
        raise RuntimeError('installed diagnostic package differs')
    return {'wheel': ledger['wheel_sha256'], 'native': native_hash, 'wrapper': wrapper_hash, 'ledger': pin}


def check_empty_pycache(folder):
    cache = folder / 'empty-pycache'
    info = cache.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
            or cache.resolve(strict=True) != cache or any(cache.iterdir())):
        raise RuntimeError('invalid bytecode isolation')
    return cache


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
               [os.fsencode(str(python)), b'-I', b'-B', b'-X',
                os.fsencode('pycache_prefix=' + str(ROOT / ('case-' + case + '-v1') / 'empty-pycache')),
                os.fsencode(str(bootstrap)), os.fsencode(case)]):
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
    check_empty_pycache(folder)
    trace = read(folder / 'trace.log', 16 * 1024 * 1024)
    synthetic = case == 'selftestgate'
    records = b'' if synthetic else read(folder / 'records.jsonl', 2 * 1024 * 1024)
    receipt_bytes = read(folder / 'receipt.json', 16384)
    validate_receipt(intent, ready, ready_bytes, json.loads(receipt_bytes), trace, records, synthetic)
    terminal = json.loads(read(folder / 'host-terminal.json', 16384))
    status = service('fdec316-case-' + case + '-v1.service')
    if (terminal.get('schema') != 'fdec316-host-terminal/v1' or terminal.get('case') != case
            or terminal.get('invocation') != ready['invocation'] or terminal.get('pid') != ready['pid']
            or terminal.get('nonce') != intent['nonce'] or terminal.get('receipt_sha256') != sha(receipt_bytes)
            or terminal.get('trace_sha256') != sha(trace) or terminal.get('records_sha256') != sha(records)
            or terminal.get('status') != status or terminal.get('cgroup_state') not in ('absent', 'empty')
            or any(status.get(key) != value for key, value in
                   {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited', 'Result': 'success',
                    'ExecMainCode': '1', 'ExecMainStatus': '0', 'InvocationID': ready['invocation'],
                    'ControlGroup': ''}.items())):
        raise RuntimeError('prior host terminal differs')
    group = Path('/sys/fs/cgroup/system.slice') / ('fdec316-case-' + case + '-v1.service')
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
                or recount.get('trace_sha256') != sha(trace) or recount.get('summary', {}).get('inputs') != EXPECTED[case]
                or (case == 'deny1' and recount.get('summary', {}).get('guard_denials') != 1)):
            raise RuntimeError('prior recount differs')


def require_case_order(case):
    index = CASES.index(case)
    for earlier in CASES[:index]:
        verify_completed(earlier)
    for later in CASES[index + 1:]:
        if service('fdec316-case-' + later + '-v1.service')['LoadState'] != 'not-found':
            raise RuntimeError('unexpected later case exists')


def start(case):
    if ACTIVE.exists():
        raise RuntimeError('previous gated case requires reconciliation')
    for other in CASES:
        check_quiescent('fdec316-case-' + other + '-v1.service')
    for other in ('deny1', 'deny2', 'deny4', '1', '2', '3', '4', '5', '6', '7', 'selftestgate'):
        check_quiescent('fdec315-case-' + other + '-v1.service')
    bootstrap = ROOT / 'profile_bootstrap.py'
    if sha(read(bootstrap, 1024 * 1024, private=False)) != BOOTSTRAP_SHA:
        raise RuntimeError('published bootstrap differs')
    folder = ROOT / ('case-' + case + '-v1')
    if folder.exists():
        raise RuntimeError('case directory already exists')
    require_case_order(case)
    for old_case, invocation, expected in (('deny1', '2110a00bd5f34ab5b45413bac65a746e', 1),
                                            ('deny2', '1948b44ccd6c449a81c2a7bd2515b740', 1),
                                            ('deny4', '47a831326f53407f939899c15681a805', 1),
                                            ('7', '73d2d6cc6524478a98aa5856c2843262', 24),
                                            ('5', 'ebf82a4f33274493b861a54dbb1a73d5', 24)):
        old = ENV_ROOT / ('case-' + old_case + '-v1')
        evidence = json.loads(read(old / 'recount-v1.json', 1024 * 1024))
        state = service('fdec315-case-' + old_case + '-v1.service')
        if (evidence.get('case') != old_case or evidence.get('invocation') != invocation
                or evidence.get('summary', {}).get('inputs') != expected
                or (old_case.startswith('deny') and evidence.get('summary', {}).get('guard_denials') != 1)
                or (not old_case.startswith('deny') and evidence.get('summary', {}).get('full_paths') != expected)
                or evidence.get('records_sha256') != sha(read(old / 'records.jsonl', 2 * 1024 * 1024))
                or evidence.get('trace_sha256') != sha(read(old / 'trace.log', 16 * 1024 * 1024))
                or any(state.get(key) != value for key, value in
                       {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited', 'Result': 'success',
                        'ExecMainCode': '1', 'ExecMainStatus': '0', 'InvocationID': invocation, 'ControlGroup': ''}.items())):
            raise RuntimeError('retained control or baseline differs')
    intent = {'schema': 'fdec316-case-intent/v1', 'case': case, 'nonce': secrets.token_hex(32)}
    save(ACTIVE, canonical(intent))
    folder.mkdir(mode=0o700, exist_ok=False)
    (folder / 'empty-pycache').mkdir(mode=0o700, exist_ok=False)
    pycache = check_empty_pycache(folder)
    save(folder / 'intent.json', canonical(intent))
    save(folder / 'trace.log', b'')
    unit = 'fdec316-case-' + case + '-v1.service'
    mode = 'default' if case.startswith('deny') else 'private'
    python = ENV_ROOT / ('diag-env-' + mode + '-v1/bin/python')
    command = ['/usr/bin/systemd-run', '--unit=' + unit, '--property=RemainAfterExit=yes',
               '--property=MemoryMax=3221225472', '--property=MemorySwapMax=0', '--property=CPUQuota=100%',
               '--property=CPUAccounting=yes',
               '--property=TasksMax=128', '--property=LimitCORE=0', '--property=UMask=0077',
               '--property=PrivateNetwork=yes', '--property=RestrictAddressFamilies=AF_ALG',
               '--property=NoNewPrivileges=yes', '--property=PrivateTmp=yes', '--property=ProtectSystem=strict',
               '--property=ReadWritePaths=' + str(ROOT), '--property=StandardOutput=null',
               '--property=StandardError=append:' + str(folder / 'trace.log'), '--property=RuntimeMaxSec=2400',
               '--property=UnsetEnvironment=LD_PRELOAD LD_LIBRARY_PATH PYTHONPATH PYTHONHOME',
               '--setenv=PATH=/usr/bin:/bin', '--setenv=LC_ALL=C.UTF-8', str(python), '-I', '-B', '-X',
               'pycache_prefix=' + str(pycache),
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
    check_empty_pycache(folder)
    live_process(ready, unit, python, bootstrap, case)
    if ready['binding'] != installed_binding(case):
        raise RuntimeError('live case binding changed')
    validate_ready(intent, ready, service(unit))
    start_record = {'schema': 'fdec316-host-start/v1', 'case': case, 'nonce': intent['nonce'],
                    'pid': ready['pid'], 'invocation': ready['invocation'], 'ready_sha256': sha(ready_bytes),
                    'bootstrap_sha256': BOOTSTRAP_SHA, 'status': status, 'private_network_observed': True,
                    'python_sha256': PYTHON_SHA}
    save(folder / 'host-start.json', canonical(start_record))
    save(folder / 'gate.json', ready_bytes)
    print('Gated case started:', case)


def validate_receipt(intent, ready, ready_bytes, receipt, trace, records, synthetic):
    expected = {'schema': 'fdec316-case-receipt/v1', 'case': intent['case'], 'nonce': intent['nonce'],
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
    unit = 'fdec316-case-' + case + '-v1.service'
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
    cache = check_empty_pycache(folder)
    recount_sha = None
    if not synthetic:
        recount = ROOT / 'case_recount.py'
        if sha(read(recount, 1024 * 1024, private=False)) != RECOUNT_SHA:
            raise RuntimeError('case recount differs')
        python = ENV_ROOT / 'diag-env-private-v1/bin/python'
        recount_path = folder / 'recount-v1.json'
        if not recount_path.exists():
            subprocess.run([str(python), '-I', '-B', '-X', 'pycache_prefix=' + str(cache),
                            str(recount), case, ready['invocation']],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        recount_bytes = read(recount_path, 1024 * 1024)
        counted = json.loads(recount_bytes)
        if (counted.get('case') != case or counted.get('invocation') != ready['invocation']
                or counted.get('records_sha256') != sha(records) or counted.get('trace_sha256') != sha(trace)
                or counted.get('summary', {}).get('inputs') != EXPECTED[case]
                or (case == 'deny1' and counted.get('summary', {}).get('guard_denials') != 1)):
            raise RuntimeError('case recount differs')
        recount_sha = sha(recount_bytes)
    check_empty_pycache(folder)
    result = {'schema': 'fdec316-host-terminal/v1', 'case': case, 'invocation': ready['invocation'],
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


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate record field')
        result[key] = value
    return result


def reported_resource(row):
    peak = row.get('memory_peak_bytes')
    if type(peak) is not int or peak <= 0:
        raise ValueError('invalid reported resource')
    result = {'memory_peak_bytes': peak}
    for field, names in (('memory_events', ('max', 'oom', 'oom_kill')),
                         ('memory_pressure_totals_us', ('some', 'full')),
                         ('cpu_totals_us', ('usage_usec', 'user_usec', 'system_usec'))):
        group = row.get(field)
        if not isinstance(group, dict) or any(type(group.get(key)) is not int or group[key] < 0 for key in names):
            raise ValueError('invalid reported resource')
        result[field] = {key: group[key] for key in names}
    return result


def partial_records(data, case):
    """Keep the syntactically complete record prefix; never print its contents."""
    if case not in EXPECTED or not isinstance(data, bytes):
        raise ValueError('invalid partial scope')
    expected = EXPECTED[case]
    mask = {'deny1': 1, 'short7': 7, 'short5': 5, 'long7': 7}[case]
    outcomes, unrun = {}, set()
    lines = data.splitlines(keepends=True)
    invalid, truncated, started, error_seen, ended = False, False, False, False, False
    snapshot = None
    for line in lines:
        if not line.endswith(b'\n'):
            truncated = True
            break
        try:
            row = json.loads(line.decode('utf-8'), object_pairs_hook=unique_fields,
                             parse_constant=lambda _: (_ for _ in ()).throw(ValueError('non-finite')))
            if not isinstance(row, dict) or ended:
                raise ValueError('invalid record')
            kind = row.get('kind')
            if not started:
                if (kind != 'start' or row.get('case') != case or type(row.get('mask')) is not int
                        or row['mask'] != mask or type(row.get('expected')) is not int
                        or row['expected'] != expected or type(row.get('threads')) is not int
                        or row['threads'] != 1 or row.get('test_authority') is not True):
                    raise ValueError('invalid record start')
                started = True
            elif kind == 'request':
                index, outcome, seconds = row.get('index'), row.get('outcome'), row.get('seconds')
                if (error_seen or unrun or type(index) is not int or index != len(outcomes) or index >= expected
                        or outcome not in ('valid', 'error', 'rejected_unattributed')
                        or type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds < 0
                        or (outcome == 'valid' and not isinstance(row.get('result'), dict))
                        or (case == 'deny1' and outcome != 'rejected_unattributed')
                        or (case != 'deny1' and outcome == 'rejected_unattributed')):
                    raise ValueError('invalid request record')
                outcomes[index] = outcome
                error_seen = outcome == 'error'
            elif kind == 'unrun':
                first, count = row.get('first_index'), row.get('count')
                if (not error_seen or unrun or type(first) is not int or type(count) is not int
                        or first != len(outcomes) or count != expected - first or count < 0):
                    raise ValueError('invalid unrun record')
                unrun = set(range(first, first + count))
            elif kind in ('resource', 'complete'):
                if len(outcomes) != expected or error_seen or unrun:
                    raise ValueError('unexpected completion record')
                if kind == 'resource':
                    if snapshot is not None:
                        raise ValueError('duplicate resource record')
                    snapshot = reported_resource(row)
                else:
                    if snapshot is None:
                        raise ValueError('missing resource record')
                    if row != {'kind': 'complete', 'requests': expected}:
                        raise ValueError('invalid completion record')
                    ended = True
            else:
                raise ValueError('unexpected record kind')
        except (ValueError, UnicodeDecodeError, KeyError, TypeError, RecursionError):
            invalid = True
            break
    if invalid or truncated:
        unrun.clear()
    return {'outcomes': outcomes, 'unrun': unrun, 'started': started, 'reported_resource': snapshot,
            'record_invalid': invalid, 'record_truncated': truncated}


def partial_trace_summary(module, trace, parsed, case):
    expected = EXPECTED[case]
    mask = {'deny1': 1, 'short7': 7, 'short5': 5, 'long7': 7}[case]
    try:
        raw = module.account_prefix(trace, mask, expected, parsed['outcomes'], parsed['unrun'], denial=case == 'deny1')
    except (ValueError, KeyError, UnicodeDecodeError, RecursionError):
        return {'trace_completed': 0, 'trace_full_paths': 0, 'trace_guard_denials': 0,
                'trace_fallbacks': 0, 'trace_retries': 0, 'explicit_unrun': 0,
                'trace_validation': 'validation_failed', 'trace_trailing_partial': None,
                'trace_malformed_prefix': None, 'trace_tail_unconfirmed': expected,
                'schema_valid_confirmed': 0, 'unconfirmed': expected}
    if (parsed['record_invalid'] or parsed['record_truncated']) and raw['completed'] == expected:
        raw = {'completed': 0, 'full_paths': 0, 'guard_denials': 0, 'fallbacks': 0,
               'retries': 0, 'explicit_unrun': 0}
    tail_unconfirmed = max(0, expected - raw['completed'] - raw['explicit_unrun'])
    # A role trace does not validate the JSON schema of a partial result.
    return {'trace_completed': raw['completed'], 'trace_full_paths': raw['full_paths'],
            'trace_guard_denials': raw['guard_denials'], 'trace_fallbacks': raw['fallbacks'],
            'trace_retries': raw['retries'], 'explicit_unrun': raw['explicit_unrun'],
            'trace_validation': ('incomplete_or_malformed' if raw.get('trailing_partial') or raw.get('malformed_prefix')
                                 else 'empty' if not trace else 'prefix_accounted_with_unconfirmed_tail'
                                 if tail_unconfirmed else 'accounted'),
            'trace_trailing_partial': raw.get('trailing_partial', False),
            'trace_malformed_prefix': raw.get('malformed_prefix', False),
            'trace_tail_unconfirmed': tail_unconfirmed,
            'schema_valid_confirmed': 0, 'unconfirmed': expected - raw['explicit_unrun']}


def failure(case):
    """Record a terminal failed/uncertain case without clearing its active marker."""
    active_bytes = read(ACTIVE, 16384)
    intent = json.loads(active_bytes)
    if (not isinstance(intent, dict) or set(intent) != {'schema', 'case', 'nonce'}
            or intent['schema'] != 'fdec316-case-intent/v1' or intent['case'] != case
            or not isinstance(intent['nonce'], str) or re.fullmatch('[0-9a-f]{64}', intent['nonce']) is None):
        raise RuntimeError('invalid active case')
    unit = 'fdec316-case-' + case + '-v1.service'
    status = service(unit)
    terminal = ((status['LoadState'] == 'loaded' and status['SubState'] in ('exited', 'failed')
                 and status['ActiveState'] in ('active', 'failed'))
                or (status['LoadState'] == 'not-found' and status['ActiveState'] == 'inactive'
                    and status['SubState'] == 'dead'))
    if not terminal or status['ControlGroup']:
        raise RuntimeError('case terminal state is unresolved')
    group = Path('/sys/fs/cgroup/system.slice') / unit
    assert_empty_group(group)
    folder = ROOT / ('case-' + case + '-v1')
    if not folder.is_dir() or folder.resolve(strict=True) != folder:
        expected = EXPECTED.get(case, 0)
        observation = {'schema': 'fdec316-failed-case/v1', 'case': case, 'host_gate_bound': False,
                       'status': status, 'cgroup_state': 'empty' if group.exists() else 'absent',
                       'case_directory_available': False, 'memory_events': None,
                       'accounting': {'trace_completed': 0, 'trace_full_paths': 0, 'trace_guard_denials': 0,
                                      'trace_fallbacks': 0, 'trace_retries': 0, 'explicit_unrun': 0,
                                      'trace_validation': 'case_directory_unavailable',
                                      'trace_trailing_partial': None, 'trace_malformed_prefix': None,
                                      'trace_tail_unconfirmed': expected,
                                      'schema_valid_confirmed': 0, 'unconfirmed': expected},
                       'remaining_cases': list(CASES[CASES.index(case) + 1:])}
        if service(unit) != status or read(ACTIVE, 16384) != active_bytes:
            raise RuntimeError('failure state changed during reconciliation')
        result = ROOT / ('failure-' + case + '-before-directory-v1.json')
        if result.exists():
            if read(result, 1024 * 1024) != canonical(observation):
                raise RuntimeError('failure evidence changed')
        else:
            save(result, canonical(observation))
        print('Terminal case accounted privately; active marker retained.')
        return

    def optional(name, limit):
        path = folder / name
        return read(path, limit) if path.exists() else None

    ready_bytes = optional('ready.json', 16384)
    gate_bytes = optional('gate.json', 16384)
    start_bytes = optional('host-start.json', 16384)
    intent_bytes = optional('intent.json', 16384)
    trace = optional('trace.log', 16 * 1024 * 1024)
    records = optional('records.jsonl', 2 * 1024 * 1024)
    bound = False
    if ready_bytes is not None and gate_bytes == ready_bytes and start_bytes is not None and intent_bytes == active_bytes:
        try:
            ready, start_record = json.loads(ready_bytes), json.loads(start_bytes)
            validate_ready(intent, ready, start_record['status'])
            bound = (start_record.get('schema') == 'fdec316-host-start/v1'
                     and start_record.get('nonce') == intent['nonce'] and start_record.get('pid') == ready['pid']
                     and start_record.get('invocation') == ready['invocation'] == status['InvocationID']
                     and start_record.get('ready_sha256') == sha(ready_bytes)
                     and start_record.get('bootstrap_sha256') == BOOTSTRAP_SHA
                     and start_record.get('python_sha256') == PYTHON_SHA
                     and start_record.get('private_network_observed') is True)
        except (KeyError, ValueError, TypeError):
            bound = False

    expected = EXPECTED.get(case, 0)
    accounting = {'trace_completed': 0, 'trace_full_paths': 0, 'trace_guard_denials': 0,
                  'trace_fallbacks': 0, 'trace_retries': 0, 'explicit_unrun': 0,
                  'trace_validation': 'unbound' if not bound else ('missing_trace' if trace is None else 'missing_records'),
                  'trace_trailing_partial': None, 'trace_malformed_prefix': None,
                  'trace_tail_unconfirmed': expected,
                  'schema_valid_confirmed': 0, 'unconfirmed': expected}
    record_flags = {'started': False, 'record_invalid': False, 'record_truncated': False}
    snapshot = None
    parsed = None
    if bound and records is not None and case in EXPECTED:
        parsed = partial_records(records, case)
        record_flags = {key: parsed[key] for key in ('started', 'record_invalid', 'record_truncated')}
        snapshot = parsed['reported_resource']
    if parsed is not None and trace is not None:
        source = read(ROOT / 'case-code-v1/trace_accounting.py', 1024 * 1024, private=False)
        if sha(source) != TRACE_SHA:
            raise RuntimeError('partial trace accounting differs')
        module = types.ModuleType('fdec316_partial_trace')
        exec(compile(source, 'trace_accounting.py', 'exec'), module.__dict__)
        try:
            accounting = partial_trace_summary(module, trace, parsed, case)
        except (ValueError, KeyError, UnicodeDecodeError):
            accounting['trace_validation'] = 'validation_failed'
    observation = {'schema': 'fdec316-failed-case/v1', 'case': case, 'host_gate_bound': bound,
                   'status': status, 'cgroup_state': 'empty' if group.exists() else 'absent',
                   'memory_events': None, 'reported_resource': snapshot,
                   'reported_resource_provenance': None if snapshot is None else 'in-process, nonterminal, no receipt',
                   'accounting': accounting, **record_flags,
                   'records_sha256': None if records is None else sha(records),
                   'trace_sha256': None if trace is None else sha(trace),
                   'remaining_cases': list(CASES[CASES.index(case) + 1:])}
    if group.exists() and (group / 'memory.events').is_file():
        values = {}
        for line in (group / 'memory.events').read_text(encoding='ascii').splitlines():
            key, value = line.split()
            if key in values or not value.isdecimal():
                raise RuntimeError('invalid failure memory observations')
            values[key] = int(value)
        observation['memory_events'] = values
    if service(unit) != status or read(ACTIVE, 16384) != active_bytes:
        raise RuntimeError('failure state changed during reconciliation')
    result = folder / 'failure-v1.json'
    if result.exists():
        if read(result, 1024 * 1024) != canonical(observation):
            raise RuntimeError('failure evidence changed')
    else:
        save(result, canonical(observation))
    # Keep ACTIVE so a failure can never cause a silent retry or next case.
    print('Terminal case accounted privately; active marker retained.')


def main():
    if (os.geteuid() != 0 or len(sys.argv) != 3 or sys.argv[1] not in ('start', 'finish', 'failure')
            or sys.argv[2] not in CASES):
        raise RuntimeError('invalid case control request')
    info = ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
        raise RuntimeError('invalid private case root')
    {'start': start, 'finish': finish, 'failure': failure}[sys.argv[1]](sys.argv[2])


if __name__ == '__main__':
    main()
