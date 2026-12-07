#!/usr/bin/env python3
"""One-shot, recoverable launcher preflight; private execution is disabled."""
import hashlib
import json
import os
import re
import secrets
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
CODE = ROOT / 'launcher-code-v1'
UNIT = 'fdec313-launcher-preflight-v1'
PYTHON = Path('/root/fdec267-quantization-20261205/venv/bin/python')
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
FILES = frozenset({'stage_controller.py', 'stage_lifecycle.py', 'unit_properties.py',
                   'stage_gate.py', 'private_service.py', 'private_prepare.py',
                   'protected_inputs.py', 'guard_tools.py', 'private_records.py'})
INTENT = ROOT / (UNIT + '-intent.json')
GATE = ROOT / (UNIT + '-gate.json')
ARTIFACT = ROOT / 'launcher-synthetic-v1.json'
PROOF = ROOT / (UNIT + '-terminal.json')
ENV = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8'}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeError('duplicate private record field')
        result[key] = value
    return result


def private_directory(path):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private directory')


def read_private(path, maximum=2 * 1024 * 1024):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > maximum
            or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read(maximum + 1)
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(before) != identity(info) or identity(after) != identity(before) or len(data) != info.st_size:
        raise RuntimeError('private file changed during read')
    return data


def save(path, record):
    data = json.dumps(record, sort_keys=True, separators=(',', ':')).encode('ascii')
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def code(manifest_sha):
    if re.fullmatch(r'[0-9a-f]{64}', manifest_sha) is None:
        raise RuntimeError('invalid manifest pin')
    private_directory(Path('/root'))
    private_directory(ROOT)
    private_directory(CODE)
    manifest_data = read_private(CODE / 'code-manifest.json')
    if hashlib.sha256(manifest_data).hexdigest() != manifest_sha:
        raise RuntimeError('code manifest identity differs')
    manifest = json.loads(manifest_data, object_pairs_hook=unique_object)
    if not isinstance(manifest, dict) or set(manifest) != FILES:
        raise RuntimeError('code manifest inventory differs')
    if {path.name for path in CODE.iterdir()} != FILES | {'code-manifest.json'}:
        raise RuntimeError('code directory inventory differs')
    result = {}
    for name in sorted(FILES):
        digest = manifest[name]
        if not isinstance(digest, str) or re.fullmatch(r'[0-9a-f]{64}', digest) is None:
            raise RuntimeError('invalid code digest')
        data = read_private(CODE / name)
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError('code identity differs')
        result[name] = data
    return result


def load(name, data):
    module = types.ModuleType(name)
    module.__file__ = str(CODE / (name + '.py'))
    exec(compile(data, module.__file__, 'exec'), module.__dict__)
    return module


def verify_python():
    if PYTHON.resolve(strict=True) != PYTHON_REAL or PYTHON_REAL.is_symlink():
        raise RuntimeError('interpreter path differs')
    info = PYTHON_REAL.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022:
        raise RuntimeError('interpreter permissions differ')
    with PYTHON_REAL.open('rb') as file:
        if hashlib.file_digest(file, 'sha256').hexdigest() != PYTHON_SHA:
            raise RuntimeError('interpreter identity differs')


def systemctl(*arguments):
    return subprocess.run(['/usr/bin/systemctl', *arguments], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, timeout=30, env=ENV)


def show(fields):
    result = systemctl('show', UNIT + '.service', '--no-pager', *['--property=' + field for field in fields])
    if result.returncode not in (0, 4):
        raise RuntimeError('unit status unavailable')
    output = {}
    for line in result.stdout.splitlines():
        key, separator, value = line.partition('=')
        if not separator or key in output:
            raise RuntimeError('invalid unit status')
        output[key] = value
    if set(output) != set(fields):
        raise RuntimeError('incomplete unit status')
    return output


def cgroup_state(lifecycle):
    path = Path('/sys/fs/cgroup/system.slice') / (UNIT + '.service')
    try:
        info = path.lstat()
    except FileNotFoundError:
        return lifecycle.CGROUP_ABSENT
    except OSError:
        return lifecycle.CGROUP_UNKNOWN
    if not stat.S_ISDIR(info.st_mode) or path.resolve(strict=True) != path:
        return lifecycle.CGROUP_UNKNOWN
    try:
        values = {}
        for line in (path / 'cgroup.events').read_text(encoding='ascii').splitlines():
            key, value = line.split()
            if key in values:
                return lifecycle.CGROUP_UNKNOWN
            values[key] = value
    except (OSError, ValueError):
        return lifecycle.CGROUP_UNKNOWN
    return {'0': lifecycle.CGROUP_EMPTY, '1': lifecycle.CGROUP_POPULATED}.get(values.get('populated'), lifecycle.CGROUP_UNKNOWN)


BOOTSTRAP = r'''import hashlib,json,os,re,stat,sys
from pathlib import Path
root=Path('/root/fdec313-q5-adaptive-v2-20261207'); code=root/'launcher-code-v1'
names={'stage_controller.py','stage_lifecycle.py','unit_properties.py','stage_gate.py','private_service.py','private_prepare.py','protected_inputs.py','guard_tools.py','private_records.py'}
def unique(pairs):
 d={}
 for k,v in pairs:
  if k in d: raise RuntimeError('duplicate field')
  d[k]=v
 return d
def read(path):
 i=path.lstat()
 if not stat.S_ISREG(i.st_mode) or i.st_uid!=0 or i.st_nlink!=1 or stat.S_IMODE(i.st_mode)!=0o600 or i.st_size>2097152 or path.resolve(strict=True)!=path: raise RuntimeError('invalid input')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 with os.fdopen(fd,'rb') as f:
  x=os.fstat(f.fileno()); data=f.read(2097153); y=os.fstat(f.fileno())
  if (x.st_dev,x.st_ino,x.st_size,x.st_nlink)!=(i.st_dev,i.st_ino,i.st_size,1) or (y.st_dev,y.st_ino,y.st_size,y.st_nlink)!=(x.st_dev,x.st_ino,x.st_size,1) or len(data)!=i.st_size: raise RuntimeError('changed input')
 return data
for directory in (Path('/root'),root,code):
 i=directory.lstat()
 if not stat.S_ISDIR(i.st_mode) or i.st_uid!=0 or stat.S_IMODE(i.st_mode)!=0o700 or directory.resolve(strict=True)!=directory: raise RuntimeError('invalid directory')
manifest=read(code/'code-manifest.json'); expected=sys.argv[1]
if re.fullmatch('[0-9a-f]{64}',expected) is None or hashlib.sha256(manifest).hexdigest()!=expected: raise RuntimeError('manifest mismatch')
entries=json.loads(manifest,object_pairs_hook=unique)
if not isinstance(entries,dict) or set(entries)!=names or {p.name for p in code.iterdir()}!=names|{'code-manifest.json'}: raise RuntimeError('inventory mismatch')
for name in names:
 value=entries[name]
 if not isinstance(value,str) or re.fullmatch('[0-9a-f]{64}',value) is None or hashlib.sha256(read(code/name)).hexdigest()!=value: raise RuntimeError('code mismatch')
sys.path.insert(0,str(code)); import private_service
if Path(private_service.__file__).resolve()!=code/'private_service.py': raise RuntimeError('service mismatch')
sys.argv=[str(code/'private_service.py'),sys.argv[2],sys.argv[3],expected]
raise SystemExit(private_service.private_prepare.run_sanitized(private_service.main))
'''


def launch(manifest_sha, code_bytes, lifecycle, properties):
    if any(os.path.lexists(path) for path in (INTENT, GATE, ARTIFACT, PROOF)):
        raise RuntimeError('previous stage requires reconciliation')
    state = show(('LoadState', 'ActiveState', 'SubState'))
    absent = state['LoadState'] == 'not-found' and state['ActiveState'] == 'inactive' and state['SubState'] == 'dead'
    if lifecycle.start_decision(lifecycle.ABSENT if absent else lifecycle.RUNNING, False, False, False,
                                cgroup_state(lifecycle) != lifecycle.CGROUP_ABSENT) != 'write-intent-and-launch':
        raise RuntimeError('unit already exists or remains populated')
    verify_python()
    nonce = secrets.token_hex(32)
    save(INTENT, {'schema': 'fdec313-stage-intent/v1', 'unit': UNIT,
                  'manifest': manifest_sha, 'nonce': nonce})
    args = ['/usr/bin/systemd-run', '--unit=' + UNIT, '--quiet', '--no-block',
            '--property=RemainAfterExit=yes', '--property=User=root', '--property=UMask=0077',
            '--property=CPUQuota=200%', '--property=MemoryMax=9663676416', '--property=MemorySwapMax=0',
            '--property=TasksMax=128', '--property=LimitCORE=0', '--property=RuntimeMaxSec=1800',
            '--property=ProtectSystem=strict', '--property=PrivateNetwork=yes', '--property=PrivateTmp=yes',
            '--property=NoNewPrivileges=yes', '--property=RestrictAddressFamilies=AF_ALG',
            '--property=ReadWritePaths=' + str(ROOT), '--property=StandardInput=null',
            '--property=StandardOutput=null', '--property=StandardError=null',
            '--property=Restart=no', '/usr/bin/env', '-i', 'HOME=/root', 'PATH=/usr/bin:/bin',
            'LC_ALL=C.UTF-8', str(PYTHON), '-I', '-B', '-c', BOOTSTRAP, manifest_sha, 'synthetic', nonce]
    result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=30, env=ENV)
    if result.returncode != 0:
        raise RuntimeError('unit launch uncertain; retain intent')
    fields = tuple(properties.EXPECTED) + ('MainPID', 'ControlGroup', 'InvocationID')
    deadline = time.monotonic() + 20
    while True:
        first = show(fields)
        if first.get('LoadState') == 'loaded' and first.get('ActiveState') == 'active' and first.get('SubState') == 'running':
            break
        if time.monotonic() >= deadline:
            raise RuntimeError('unit did not become observable; retain intent')
        time.sleep(0.1)
    pid = properties.validate(first, UNIT)
    second = show(fields)
    if properties.validate(second, UNIT) != pid or second['InvocationID'] != first['InvocationID']:
        raise RuntimeError('unit identity changed; retain intent')
    if code(manifest_sha) != code_bytes:
        raise RuntimeError('code changed; retain intent')
    final = show(fields)
    if properties.validate(final, UNIT) != pid or final['InvocationID'] != first['InvocationID']:
        raise RuntimeError('unit identity changed before release; retain intent')
    save(GATE, {'schema': 'fdec313-stage-gate/v1', 'unit': UNIT, 'pid': pid,
                'nonce': nonce, 'manifest': manifest_sha, 'invocation': first['InvocationID']})
    print('Synthetic launcher stage released after live isolation checks.')


def terminal_state_valid(state, invocation):
    required = {'LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode',
                'ExecMainStatus', 'ControlGroup', 'InvocationID'}
    return (isinstance(state, dict) and set(state) == required
            and (state['LoadState'], state['ActiveState'], state['SubState'], state['Result'],
                 state['ExecMainCode'], state['ExecMainStatus']) == ('loaded', 'active', 'exited', 'success', '1', '0')
            and state['ControlGroup'] in ('', '/system.slice/' + UNIT + '.service')
            and state['InvocationID'] == invocation)


def finish(manifest_sha, code_bytes, lifecycle, gate_module):
    intent = json.loads(read_private(INTENT), object_pairs_hook=unique_object)
    if (set(intent) != {'schema', 'unit', 'manifest', 'nonce'}
            or intent['schema'] != 'fdec313-stage-intent/v1' or intent['unit'] != UNIT
            or intent['manifest'] != manifest_sha or re.fullmatch(r'[0-9a-f]{64}', intent['nonce']) is None):
        raise RuntimeError('intent identity differs')
    fields = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus', 'ControlGroup', 'InvocationID')
    state = show(fields)
    if state['LoadState'] == 'not-found' or (state['ActiveState'] == 'inactive' and state['SubState'] == 'dead'):
        unit_state = lifecycle.ABSENT
    elif state['LoadState'] == 'loaded' and state['ActiveState'] == 'active' and state['SubState'] == 'exited' and (state['Result'], state['ExecMainCode'], state['ExecMainStatus']) == ('success', '1', '0'):
        unit_state = lifecycle.SUCCEEDED
    elif state['LoadState'] == 'loaded' and state['ActiveState'] in ('active', 'activating') and state['SubState'] != 'exited':
        unit_state = lifecycle.RUNNING
    else:
        unit_state = lifecycle.FAILED
    if state['ControlGroup'] not in ('', '/system.slice/' + UNIT + '.service'):
        raise RuntimeError('terminal cgroup identity differs')
    group = cgroup_state(lifecycle)
    proof_exists = os.path.lexists(PROOF)
    gate_data = read_private(GATE) if os.path.lexists(GATE) else None
    gate = json.loads(gate_data, object_pairs_hook=unique_object) if gate_data is not None else None
    artifact = json.loads(read_private(ARTIFACT), object_pairs_hook=unique_object) if os.path.lexists(ARTIFACT) else None
    artifact_valid = False
    if gate is not None and artifact is not None:
        pid = gate.get('pid')
        invocation = gate_module.validate(json.dumps(gate).encode('ascii'), UNIT, pid, intent['nonce'], manifest_sha)
        artifact_valid = artifact == {'schema': 'fdec313-launcher-probe/v1', 'phase': 'complete',
                                      'unit': UNIT, 'pid': pid, 'nonce': intent['nonce'],
                                      'manifest': manifest_sha, 'invocation': invocation}
        if unit_state == lifecycle.SUCCEEDED and state['InvocationID'] != invocation:
            artifact_valid = False
    artifact_sha = hashlib.sha256(read_private(ARTIFACT)).hexdigest() if artifact_valid else None
    common = {'schema': 'fdec313-stage-terminal/v1', 'unit': UNIT, 'phase': 'complete',
              'manifest': manifest_sha, 'nonce': intent['nonce'],
              'invocation': gate.get('invocation') if gate else None, 'artifact_sha256': artifact_sha,
              'gate_sha256': hashlib.sha256(gate_data).hexdigest() if gate_data is not None else None}
    proof_valid = False
    if proof_exists:
        proof = json.loads(read_private(PROOF), object_pairs_hook=unique_object)
        proof_valid = (isinstance(proof, dict) and set(proof) == set(common) | {'terminal_state', 'cgroup_state'}
                       and all(proof.get(key) == value for key, value in common.items())
                       and proof['cgroup_state'] in (lifecycle.CGROUP_ABSENT, lifecycle.CGROUP_EMPTY)
                       and terminal_state_valid(proof['terminal_state'], common['invocation'])
                       and (unit_state != lifecycle.SUCCEEDED or proof['terminal_state'] == state))
    decision = lifecycle.finish_decision(unit_state, True, proof_exists, proof_valid, artifact_valid,
                                         code(manifest_sha) == code_bytes, group)
    if decision == 'wait':
        print('Synthetic launcher stage is still running.')
        return
    if decision == 'write-proof':
        if not terminal_state_valid(state, common['invocation']):
            raise RuntimeError('terminal state differs')
        save(PROOF, dict(common, terminal_state=state, cgroup_state=group))
        decision = 'stop-unit'
    if decision == 'stop-unit':
        stopped = systemctl('stop', UNIT + '.service')
        if stopped.returncode != 0:
            raise RuntimeError('unit stop uncertain; retain intent')
        if cgroup_state(lifecycle) not in (lifecycle.CGROUP_ABSENT, lifecycle.CGROUP_EMPTY):
            raise RuntimeError('unit cgroup remains active; retain intent')
        decision = 'clear-intent'
    if decision == 'clear-intent':
        INTENT.unlink()
        directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        print('Synthetic launcher stage reconciled.')
        return
    raise RuntimeError('stage failed or remains uncertain; retain evidence')


def main():
    import fcntl
    os.umask(0o077)
    if os.geteuid() != 0 or len(sys.argv) != 3 or sys.argv[1] not in ('start', 'finish'):
        raise RuntimeError('invalid controller request')
    if (sys.version_info[:2] != (3, 13) or Path(sys.executable).resolve(strict=True) != PYTHON_REAL
            or Path(__file__).resolve(strict=True) != CODE / 'stage_controller.py'):
        raise RuntimeError('controller interpreter or path differs')
    verify_python()
    action, manifest_sha = sys.argv[1:]
    code_bytes = code(manifest_sha)
    lifecycle = load('stage_lifecycle', code_bytes['stage_lifecycle.py'])
    properties = load('unit_properties', code_bytes['unit_properties.py'])
    gate_module = load('stage_gate', code_bytes['stage_gate.py'])
    lock = ROOT / 'launcher.lock'
    fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, 'r+b') as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600:
            raise RuntimeError('invalid stage lock')
        fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == 'start':
            launch(manifest_sha, code_bytes, lifecycle, properties)
        else:
            finish(manifest_sha, code_bytes, lifecycle, gate_module)


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('Stage controller refused or requires reconciliation.', file=sys.stderr)
        raise SystemExit(1)
