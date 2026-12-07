#!/usr/bin/env python3
"""One-shot, fail-closed controller for the private 3 GiB CPU cases."""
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

ROOT = Path('/root/fdec314-q5-three-gib-20261207')
CODE = ROOT / 'code-v1'
FILES = frozenset({'budget_control.py', 'budget_worker.py', 'budget_controller.py'})
PYTHON = Path('/root/fdec267-quantization-20261205/venv/bin/python')
PYTHON_REAL = Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
PYTHON_SHA = '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'
UNITS = {'preflight': 'fdec314-preflight-v1', 'short': 'fdec314-short-v1', 'long': 'fdec314-long-v1'}
ENV = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8'}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeError('duplicate private field')
        result[key] = value
    return result


def directory(path):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
            or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private directory')


def read(path, limit=2 * 1024 * 1024):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > limit or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read(limit + 1)
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after) or len(data) != info.st_size:
        raise RuntimeError('private file changed')
    return data


def code(manifest):
    if not isinstance(manifest, str) or re.fullmatch(r'[0-9a-f]{64}', manifest) is None:
        raise RuntimeError('invalid code identity')
    for path in (Path('/root'), ROOT, CODE):
        directory(path)
    raw = read(CODE / 'code-manifest.json')
    if hashlib.sha256(raw).hexdigest() != manifest:
        raise RuntimeError('code manifest differs')
    entries = json.loads(raw, object_pairs_hook=unique)
    if (not isinstance(entries, dict) or set(entries) != FILES
            or {item.name for item in CODE.iterdir()} != FILES | {'code-manifest.json'}):
        raise RuntimeError('code inventory differs')
    result = {}
    for name in sorted(FILES):
        data = read(CODE / name)
        if (not isinstance(entries[name], str) or re.fullmatch(r'[0-9a-f]{64}', entries[name]) is None
                or hashlib.sha256(data).hexdigest() != entries[name]):
            raise RuntimeError('code differs')
        result[name] = data
    return result


def module(name, data):
    result = types.ModuleType(name)
    result.__file__ = str(CODE / (name + '.py'))
    sys.modules[name] = result
    exec(compile(data, result.__file__, 'exec'), result.__dict__)
    return result


def save(path, value):
    data = json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def systemctl(*arguments):
    return subprocess.run(['/usr/bin/systemctl', *arguments], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30, env=ENV)


def show(unit, fields):
    process = systemctl('show', unit + '.service', '--no-pager', *['--property=' + field for field in fields])
    if process.returncode not in (0, 4):
        raise RuntimeError('unit status unavailable')
    values = {}
    for line in process.stdout.splitlines():
        key, separator, value = line.partition('=')
        if not separator or key in values:
            raise RuntimeError('invalid unit status')
        values[key] = value
    if set(values) != set(fields):
        raise RuntimeError('unit status incomplete')
    return values


def cgroup(unit):
    path = Path('/sys/fs/cgroup/system.slice') / (unit + '.service')
    try:
        info = path.lstat()
    except FileNotFoundError:
        return 'absent'
    except OSError:
        return 'unknown'
    if not stat.S_ISDIR(info.st_mode) or path.resolve(strict=True) != path:
        return 'unknown'
    try:
        entries = {}
        for line in (path / 'cgroup.events').read_text(encoding='ascii').splitlines():
            key, value = line.split()
            if key in entries:
                return 'unknown'
            entries[key] = value
    except (OSError, ValueError):
        return 'unknown'
    return {'0': 'empty', '1': 'populated'}.get(entries.get('populated'), 'unknown')


def verify_python():
    if PYTHON.resolve(strict=True) != PYTHON_REAL or PYTHON_REAL.is_symlink():
        raise RuntimeError('interpreter path differs')
    info = PYTHON_REAL.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022:
        raise RuntimeError('interpreter permissions differ')
    with PYTHON_REAL.open('rb') as file:
        if hashlib.file_digest(file, 'sha256').hexdigest() != PYTHON_SHA:
            raise RuntimeError('interpreter identity differs')


def host_capacity():
    values = {}
    for line in Path('/proc/meminfo').read_text(encoding='ascii').splitlines():
        key, separator, rest = line.partition(':')
        if separator and key == 'MemAvailable':
            if key in values:
                raise RuntimeError('duplicate host memory')
            parts = rest.split()
            if len(parts) != 2 or parts[1] != 'kB' or not parts[0].isdigit():
                raise RuntimeError('invalid host memory')
            values[key] = int(parts[0]) * 1024
    if values.get('MemAvailable', 0) < 4 * 1024**3:
        raise RuntimeError('insufficient host memory headroom')


def paths(mode):
    unit = UNITS[mode]
    artifact = ROOT / ('preflight-v1.json' if mode == 'preflight' else 'result-' + mode + '-v1.json')
    return unit, ROOT / (unit + '-intent.json'), ROOT / (unit + '-gate.json'), ROOT / (unit + '-terminal.json'), artifact


def prior_quiescent(prior):
    prior.configure('long')
    prior.base.require_prior_stages_quiescent(prior.lifecycle)
    for mode in ('deny', 'small', 'adaptive'):
        unit = 'fdec313-case-' + mode + '-v1'
        state = show(unit, ('LoadState', 'ActiveState', 'SubState', 'ControlGroup'))
        if (state['LoadState'] not in ('loaded', 'not-found')
                or (state['ActiveState'], state['SubState'], state['ControlGroup']) != ('inactive', 'dead', '')
                or cgroup(unit) not in ('absent', 'empty')):
            raise RuntimeError('prior unit is not quiescent')
        prior.verified_case(mode, '165248e3289b1c94bc76a3d0d0c63410c36a1e650f48006ed5f974f7d662eb7a')


def no_other_unit(mode):
    for other in UNITS:
        if other == mode:
            continue
        unit, intent, _, _, _ = paths(other)
        if os.path.lexists(intent):
            raise RuntimeError('another stage requires reconciliation')
        state = show(unit, ('LoadState', 'ActiveState', 'SubState', 'ControlGroup'))
        if (state['LoadState'] not in ('loaded', 'not-found')
                or (state['ActiveState'], state['SubState'], state['ControlGroup']) != ('inactive', 'dead', '')
                or cgroup(unit) not in ('absent', 'empty')):
            raise RuntimeError('another stage is not quiescent')


def terminal_valid(state, unit, invocation):
    fields = {'LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode',
              'ExecMainStatus', 'ControlGroup', 'InvocationID', 'MemoryPeak'}
    return (isinstance(state, dict) and set(state) == fields
            and (state['LoadState'], state['ActiveState'], state['SubState'], state['Result'],
                 state['ExecMainCode'], state['ExecMainStatus']) == ('loaded', 'active', 'exited', 'success', '1', '0')
            and state['ControlGroup'] in ('', '/system.slice/' + unit + '.service')
            and state['InvocationID'] == invocation and state['MemoryPeak'].isascii()
            and state['MemoryPeak'].isdigit() and int(state['MemoryPeak']) > 0)


def verify_artifact(mode, data, unit, pid, nonce, manifest, invocation, control, worker):
    value = json.loads(data, object_pairs_hook=unique)
    common = {'unit': unit, 'pid': pid, 'nonce': nonce, 'manifest': manifest, 'invocation': invocation}
    if not isinstance(value, dict) or any(value.get(key) != expected for key, expected in common.items()):
        raise RuntimeError('stage artifact identity differs')
    if mode == 'preflight':
        if (set(value) != {'schema', 'phase', 'unit', 'pid', 'nonce', 'manifest', 'invocation', 'resources'}
                or value['schema'] != 'fdec314-preflight/v1' or value['phase'] != 'complete'
                or not isinstance(value['resources'], dict)):
            raise RuntimeError('preflight artifact differs')
        control.validate_sample(value['resources'])
        return {'worker_outcome': 'preflight'}
    fields = {'schema', 'phase', 'unit', 'mode', 'pid', 'nonce', 'manifest', 'invocation',
              'case_sha256', 'baseline_case_sha256', 'metrics', 'report', 'resources', 'comparison',
              'worker_outcome', 'worker_full_path'}
    if (set(value) != fields or value['schema'] != 'fdec314-case/v1' or value['phase'] != 'accounted'
            or value['mode'] != mode or not isinstance(value['resources'], dict)
            or not isinstance(value['comparison'], dict)):
        raise RuntimeError('case artifact differs')
    case_mode = 'small' if mode == 'short' else 'adaptive'
    work = ROOT / ('case-' + case_mode + '-v1')
    case_data = read(work / 'case.json')
    baseline_data = read(worker.PRIOR / ('case-' + case_mode + '-v1') / 'case.json')
    if (hashlib.sha256(case_data).hexdigest() != value['case_sha256']
            or hashlib.sha256(baseline_data).hexdigest() != value['baseline_case_sha256']):
        raise RuntimeError('case proof identity differs')
    case = json.loads(case_data, object_pairs_hook=unique)
    baseline = json.loads(baseline_data, object_pairs_hook=unique)
    worker.match_baseline_inputs(case, baseline)
    import case_runner
    worker.bound_outputs(work, case, case_runner)
    worker.bound_outputs(worker.PRIOR / ('case-' + case_mode + '-v1'), baseline, case_runner)
    if case.get('metrics') != value['metrics'] or case.get('report') != value['report']:
        raise RuntimeError('case proof differs')
    control.validate_sample(value['resources'])
    events = value['resources'].get('events')
    outcome = control.classify('success', value['metrics'], value['report'], events)
    full_path = outcome == 'records_complete' and control.full_path_ok(value['report'], 24 if mode == 'short' else 1)
    if outcome != value['worker_outcome'] or full_path != value['worker_full_path']:
        raise RuntimeError('case outcome differs')
    if (read(work / 'case.json') != case_data
            or read(worker.PRIOR / ('case-' + case_mode + '-v1') / 'case.json') != baseline_data):
        raise RuntimeError('case proof changed')
    return {'worker_outcome': outcome, 'worker_full_path': full_path}


def verified_terminal(mode, manifest, control, worker):
    unit, intent, gate_path, proof_path, artifact_path = paths(mode)
    if os.path.lexists(intent):
        raise RuntimeError('previous stage requires reconciliation')
    state = show(unit, ('LoadState', 'ActiveState', 'SubState', 'ControlGroup'))
    if (state['LoadState'] not in ('loaded', 'not-found')
            or (state['ActiveState'], state['SubState'], state['ControlGroup']) != ('inactive', 'dead', '')
            or cgroup(unit) not in ('absent', 'empty')):
        raise RuntimeError('previous stage still active')
    gate_data, artifact_data, proof_data = (read(path) for path in (gate_path, artifact_path, proof_path))
    gate = json.loads(gate_data, object_pairs_hook=unique)
    if not isinstance(gate, dict):
        raise RuntimeError('invalid previous gate')
    pid, nonce = gate.get('pid'), gate.get('nonce')
    invocation = control.validate_gate(gate_data, unit, pid, nonce, manifest)
    summary = verify_artifact(mode, artifact_data, unit, pid, nonce, manifest, invocation, control, worker)
    proof = json.loads(proof_data, object_pairs_hook=unique)
    common = {'schema': 'fdec314-terminal/v1', 'phase': 'complete', 'unit': unit, 'mode': mode,
              'manifest': manifest, 'nonce': nonce, 'invocation': invocation,
              'gate_sha256': hashlib.sha256(gate_data).hexdigest(),
              'artifact_sha256': hashlib.sha256(artifact_data).hexdigest(), 'summary': summary}
    if (not isinstance(proof, dict) or set(proof) != set(common) | {'terminal_state', 'cgroup_state'}
            or any(proof.get(key) != value for key, value in common.items())
            or proof['cgroup_state'] not in ('absent', 'empty')
            or not terminal_valid(proof['terminal_state'], unit, invocation)):
        raise RuntimeError('previous terminal proof differs')
    for path, data in ((gate_path, gate_data), (artifact_path, artifact_data), (proof_path, proof_data)):
        if read(path) != data:
            raise RuntimeError('previous stage evidence changed')
    return summary


def start(mode, manifest, original_code, control, worker, prior):
    unit, intent, gate, proof, artifact = paths(mode)
    if any(os.path.lexists(path) for path in (intent, gate, proof, artifact)):
        raise RuntimeError('previous stage requires reconciliation')
    if mode != 'preflight':
        case_mode = 'small' if mode == 'short' else 'adaptive'
        if os.path.lexists(ROOT / ('case-' + case_mode + '-v1')):
            raise RuntimeError('partial case requires reconciliation')
    prior_quiescent(prior)
    no_other_unit(mode)
    if mode in ('short', 'long'):
        verified_terminal('preflight', manifest, control, worker)
    if mode == 'long':
        verified_terminal('short', manifest, control, worker)
    current = show(unit, ('LoadState', 'ActiveState', 'SubState'))
    if (current != {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead'}
            or cgroup(unit) != 'absent'):
        raise RuntimeError('unit already exists or remains populated')
    verify_python()
    host_capacity()
    nonce = secrets.token_hex(32)
    save(intent, {'schema': 'fdec314-intent/v1', 'unit': unit, 'mode': mode, 'manifest': manifest, 'nonce': nonce})
    seconds = 10800 if mode == 'short' else 5400 if mode == 'long' else 1800
    args = ['/usr/bin/systemd-run', '--unit=' + unit, '--quiet', '--no-block',
            '--property=RemainAfterExit=yes', '--property=User=root', '--property=UMask=0077',
            '--property=CPUQuota=200%', '--property=MemoryMax=3221225472', '--property=MemorySwapMax=0',
            '--property=TasksMax=128', '--property=LimitCORE=0', '--property=RuntimeMaxSec=' + str(seconds),
            '--property=ProtectSystem=strict', '--property=PrivateNetwork=yes', '--property=PrivateTmp=yes',
            '--property=NoNewPrivileges=yes', '--property=RestrictAddressFamilies=AF_ALG',
            '--property=ReadWritePaths=' + str(ROOT), '--property=StandardInput=null',
            '--property=StandardOutput=null', '--property=StandardError=null', '--property=Restart=no',
            '/usr/bin/env', '-i', 'HOME=/root', 'PATH=/usr/bin:/bin', 'LC_ALL=C.UTF-8',
            str(PYTHON), '-I', '-B', str(CODE / 'budget_worker.py'), mode, nonce, manifest]
    process = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, timeout=30, env=ENV)
    if process.returncode != 0:
        raise RuntimeError('unit launch uncertain; retain intent')
    fields = tuple(control.LIVE_PROPERTIES) + ('RuntimeMaxUSec', 'MainPID', 'ControlGroup', 'InvocationID')
    deadline = time.monotonic() + 20
    while True:
        first = show(unit, fields)
        if first.get('LoadState') == 'loaded' and first.get('ActiveState') == 'active' and first.get('SubState') == 'running':
            break
        if time.monotonic() >= deadline:
            raise RuntimeError('unit not observable; retain intent')
        time.sleep(0.1)
    runtime = '3h' if seconds == 10800 else '1h 30min' if seconds == 5400 else '30min'
    pid = control.validate_live(first, unit, runtime)
    second = show(unit, fields)
    if control.validate_live(second, unit, runtime) != pid or second['InvocationID'] != first['InvocationID']:
        raise RuntimeError('unit identity changed; retain intent')
    if code(manifest) != original_code:
        raise RuntimeError('code changed; retain intent')
    final = show(unit, fields)
    if control.validate_live(final, unit, runtime) != pid or final['InvocationID'] != first['InvocationID']:
        raise RuntimeError('unit identity changed before release; retain intent')
    save(gate, {'schema': 'fdec314-gate/v1', 'unit': unit, 'pid': pid, 'nonce': nonce,
                'manifest': manifest, 'invocation': first['InvocationID']})
    print('Capped stage released after live isolation checks.')


def finish(mode, manifest, original_code, control, worker, prior):
    unit, intent_path, gate_path, proof_path, artifact_path = paths(mode)
    intent = json.loads(read(intent_path), object_pairs_hook=unique)
    if (not isinstance(intent, dict) or set(intent) != {'schema', 'unit', 'mode', 'manifest', 'nonce'}
            or intent['schema'] != 'fdec314-intent/v1' or intent['unit'] != unit or intent['mode'] != mode
            or intent['manifest'] != manifest or not isinstance(intent['nonce'], str)
            or re.fullmatch(r'[0-9a-f]{64}', intent['nonce']) is None):
        raise RuntimeError('stage intent differs')
    fields = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode',
              'ExecMainStatus', 'ControlGroup', 'InvocationID', 'MemoryPeak')
    state = show(unit, fields)
    if state['LoadState'] == 'loaded' and state['ActiveState'] in ('active', 'activating') and state['SubState'] != 'exited':
        print('Capped stage is still running.')
        return
    group = cgroup(unit)
    if group not in ('absent', 'empty'):
        raise RuntimeError('stage cgroup is not quiescent')
    if state['ControlGroup'] not in ('', '/system.slice/' + unit + '.service'):
        raise RuntimeError('terminal cgroup identity differs')
    if not os.path.lexists(gate_path):
        raise RuntimeError('missing gate; retain intent and partial evidence')
    gate_data = read(gate_path)
    gate = json.loads(gate_data, object_pairs_hook=unique)
    if not isinstance(gate, dict):
        raise RuntimeError('invalid gate')
    pid = gate.get('pid')
    invocation = control.validate_gate(gate_data, unit, pid, intent['nonce'], manifest)
    successful = terminal_valid(state, unit, invocation)
    absent = (state['LoadState'] in ('loaded', 'not-found')
              and (state['ActiveState'], state['SubState'], state['ControlGroup']) == ('inactive', 'dead', ''))
    if not successful and not (absent and os.path.lexists(proof_path)):
        if not absent and state['InvocationID'] != invocation:
            raise RuntimeError('terminal invocation differs; retain evidence')
        # A failed or killed unit may have partial private output and no final
        # counters. Preserve the unit, intent and files for explicit recovery.
        failure_path = ROOT / (unit + '-failure.json')
        if not os.path.lexists(failure_path):
            available = {}
            for name in ('phase-' + mode + '-v1.json', 'before-child-' + mode + '-v1.json',
                         'after-child-' + mode + '-v1.json', 'resources-' + mode + '-1.json',
                         'resources-' + mode + '-2.json'):
                path = ROOT / name
                if os.path.lexists(path):
                    available[name] = hashlib.sha256(read(path)).hexdigest()
            terminal_resources = None
            if group == 'empty':
                try:
                    terminal_resources = worker.snapshot(control, unit)
                    control.validate_sample(terminal_resources)
                except (OSError, ValueError):
                    terminal_resources = None
            save(failure_path, {'schema': 'fdec314-failure/v1', 'phase': 'partial-or-unknown',
                                'unit': unit, 'mode': mode, 'manifest': manifest,
                                'gate_sha256': hashlib.sha256(gate_data).hexdigest(),
                                'terminal_state': state, 'cgroup_state': group,
                                'terminal_resources': terminal_resources,
                                'available_phase_sha256': available, 'postcheck_verified': False})
        raise RuntimeError('stage failed; retain intent and partial evidence')
    artifact_data = read(artifact_path)
    summary = verify_artifact(mode, artifact_data, unit, pid, intent['nonce'], manifest, invocation, control, worker)
    if code(manifest) != original_code:
        raise RuntimeError('code changed during stage')
    prior_quiescent(prior)
    common = {'schema': 'fdec314-terminal/v1', 'phase': 'complete', 'unit': unit, 'mode': mode,
              'manifest': manifest, 'nonce': intent['nonce'], 'invocation': invocation,
              'gate_sha256': hashlib.sha256(gate_data).hexdigest(),
              'artifact_sha256': hashlib.sha256(artifact_data).hexdigest(), 'summary': summary}
    if os.path.lexists(proof_path):
        proof = json.loads(read(proof_path), object_pairs_hook=unique)
        if (not isinstance(proof, dict) or set(proof) != set(common) | {'terminal_state', 'cgroup_state'}
                or any(proof.get(key) != value for key, value in common.items())
                or proof['cgroup_state'] not in ('absent', 'empty')
                or not terminal_valid(proof['terminal_state'], unit, invocation)
                or (successful and proof['terminal_state'] != state)):
            raise RuntimeError('terminal proof differs')
    else:
        if not successful:
            raise RuntimeError('terminal state cannot establish completion')
        save(proof_path, dict(common, terminal_state=state, cgroup_state=group))
    if successful:
        if systemctl('stop', unit + '.service').returncode != 0 or cgroup(unit) not in ('absent', 'empty'):
            raise RuntimeError('unit stop uncertain; retain intent')
    intent_path.unlink()
    fd = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    print('Capped stage reconciled.')


def main():
    import fcntl
    os.umask(0o077)
    if (os.geteuid() != 0 or len(sys.argv) != 4 or sys.argv[1] not in ('start', 'finish')
            or sys.argv[2] not in UNITS or sys.version_info[:2] != (3, 13)
            or Path(sys.executable).resolve(strict=True) != PYTHON_REAL
            or Path(__file__).resolve(strict=True) != CODE / 'budget_controller.py'):
        raise RuntimeError('controller identity differs')
    action, mode, manifest = sys.argv[1:]
    original_code = code(manifest)
    control = module('budget_control', original_code['budget_control.py'])
    worker = module('budget_worker', original_code['budget_worker.py'])
    worker.verify_code(worker.PRIOR_CODE, worker.PRIOR_MANIFEST, worker.PRIOR_FILES)
    sys.path.insert(0, str(worker.PRIOR_CODE))
    import case_controller as prior
    fd = os.open(ROOT / 'controller.lock', os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'r+b') as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600:
            raise RuntimeError('invalid stage lock')
        fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        (start if action == 'start' else finish)(mode, manifest, original_code, control, worker, prior)


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('Capped controller refused or requires reconciliation.', file=sys.stderr)
        raise SystemExit(1)
