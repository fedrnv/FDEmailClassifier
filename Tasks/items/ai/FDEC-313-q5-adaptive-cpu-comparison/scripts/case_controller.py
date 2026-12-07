#!/usr/bin/env python3
"""One-shot controller for the qualified synthetic and selected case stages."""
import fcntl
import hashlib
import json
import os
import re
import secrets
import stat
import subprocess
import sys
import time
from pathlib import Path
import case_records
import stage_controller as base
import stage_gate
import stage_lifecycle as lifecycle
import unit_properties as properties

ROOT = base.ROOT
CODE = ROOT / 'case-launcher-code-v1'
MODES = ('deny', 'small', 'large', 'adaptive', 'long')
FILES = base.FILES | frozenset({'case_controller.py', 'case_service.py', 'case_runner.py',
                               'case_inputs.py', 'case_io.py', 'case_accounting.py',
                               'case_records.py', 'build_terminal_binding.py', 'strict_parser.py',
                               'trace_parser.py'})
PROFILES = {'synthetic': ('fdec313-case-preflight-v1', ROOT / 'case-synthetic-v1.json')}
PROFILES.update({mode: ('fdec313-case-' + mode + '-v1', ROOT / ('case-' + mode + '-v1') / 'stage-completion.json')
                 for mode in MODES})


def configure(mode):
    base.CODE = CODE
    base.FILES = FILES
    base.PROFILES = PROFILES
    base.configure(mode)
    base.BOOTSTRAP = base.BOOTSTRAP.replace('launcher-code-v4', 'case-launcher-code-v1')
    base.BOOTSTRAP = base.BOOTSTRAP.replace('private_service', 'case_service')
    start = base.BOOTSTRAP.index('names=')
    end = base.BOOTSTRAP.index('\ndef unique', start)
    base.BOOTSTRAP = (base.BOOTSTRAP[:start] + 'names=' + repr(set(FILES)) + base.BOOTSTRAP[end:])


def verified_case(mode, manifest):
    unit, receipt_path = PROFILES[mode]
    gate_data = base.read_private(ROOT / (unit + '-gate.json'))
    gate = json.loads(gate_data, object_pairs_hook=base.unique_object)
    if not isinstance(gate, dict):
        raise RuntimeError('invalid prior case gate')
    pid, nonce = gate.get('pid'), gate.get('nonce')
    invocation = stage_gate.validate(gate_data, unit, pid, nonce, manifest)
    receipt_data = base.read_private(receipt_path)
    case_data = base.read_private(receipt_path.parent / 'case.json')
    verified = case_records.verify(mode, receipt_data, case_data, pid, nonce, manifest, invocation, base.sha_file)
    terminal_data = base.read_private(ROOT / (unit + '-terminal.json'))
    terminal = json.loads(terminal_data, object_pairs_hook=base.unique_object)
    common = {'schema': 'fdec313-stage-terminal/v1', 'unit': unit, 'phase': 'complete',
              'manifest': manifest, 'nonce': nonce, 'invocation': invocation,
              'artifact_sha256': verified['receipt_sha256'], 'case_sha256': verified['case_sha256'],
              'gate_sha256': hashlib.sha256(gate_data).hexdigest()}
    if (not isinstance(terminal, dict) or set(terminal) != set(common) | {'terminal_state', 'cgroup_state'}
            or any(terminal.get(key) != value for key, value in common.items())
            or terminal['cgroup_state'] not in (lifecycle.CGROUP_ABSENT, lifecycle.CGROUP_EMPTY)
            or not base.terminal_state_valid(terminal['terminal_state'], invocation, unit)):
        raise RuntimeError('prior case terminal differs')
    for path, data in ((ROOT / (unit + '-gate.json'), gate_data), (receipt_path, receipt_data),
                       (receipt_path.parent / 'case.json', case_data), (ROOT / (unit + '-terminal.json'), terminal_data)):
        if base.read_private(path) != data:
            raise RuntimeError('prior case evidence changed')


def launch(manifest, code_bytes):
    if any(os.path.lexists(path) for path in (base.INTENT, base.GATE, base.ARTIFACT, base.PROOF)):
        raise RuntimeError('previous case requires reconciliation')
    if base.MODE != 'synthetic' and os.path.lexists(base.ARTIFACT.parent):
        raise RuntimeError('partial case requires reconciliation')
    base.require_prior_stages_quiescent(lifecycle)
    base.require_other_stage_quiescent(lifecycle)
    if base.MODE != 'synthetic':
        base.require_synthetic_proof(manifest, lifecycle, stage_gate)
        for earlier in MODES[:MODES.index(base.MODE)]:
            verified_case(earlier, manifest)
    state = base.show(('LoadState', 'ActiveState', 'SubState'))
    absent = state == {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead'}
    if lifecycle.start_decision(lifecycle.ABSENT if absent else lifecycle.RUNNING, False, False, False,
                                base.cgroup_state(lifecycle) != lifecycle.CGROUP_ABSENT) != 'write-intent-and-launch':
        raise RuntimeError('unit already exists or remains populated')
    base.verify_python()
    nonce = secrets.token_hex(32)
    base.save(base.INTENT, {'schema': 'fdec313-stage-intent/v1', 'unit': base.UNIT,
                            'manifest': manifest, 'nonce': nonce})
    seconds = 10800 if base.MODE in ('small', 'large') else 5400 if base.MODE != 'synthetic' else 1800
    args = ['/usr/bin/systemd-run', '--unit=' + base.UNIT, '--quiet', '--no-block',
            '--property=RemainAfterExit=yes', '--property=User=root', '--property=UMask=0077',
            '--property=CPUQuota=200%', '--property=MemoryMax=9663676416', '--property=MemorySwapMax=0',
            '--property=TasksMax=128', '--property=LimitCORE=0', '--property=RuntimeMaxSec=' + str(seconds),
            '--property=ProtectSystem=strict', '--property=PrivateNetwork=yes', '--property=PrivateTmp=yes',
            '--property=NoNewPrivileges=yes', '--property=RestrictAddressFamilies=AF_ALG',
            '--property=ReadWritePaths=' + str(ROOT), '--property=StandardInput=null',
            '--property=StandardOutput=null', '--property=StandardError=null', '--property=Restart=no',
            '/usr/bin/env', '-i', 'HOME=/root', 'PATH=/usr/bin:/bin', 'LC_ALL=C.UTF-8',
            str(base.PYTHON), '-I', '-B', '-c', base.BOOTSTRAP, manifest, base.MODE, nonce]
    result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=30, env=base.ENV)
    if result.returncode != 0:
        raise RuntimeError('unit launch uncertain; retain intent')
    fields = tuple(properties.EXPECTED) + ('MainPID', 'ControlGroup', 'InvocationID')
    deadline = time.monotonic() + 20
    while True:
        first = base.show(fields)
        if first.get('LoadState') == 'loaded' and first.get('ActiveState') == 'active' and first.get('SubState') == 'running':
            break
        if time.monotonic() >= deadline:
            raise RuntimeError('unit not observable; retain intent')
        time.sleep(0.1)
    runtime = '3h' if seconds == 10800 else '1h 30min' if seconds == 5400 else '30min'
    pid = properties.validate(first, base.UNIT, runtime)
    second = base.show(fields)
    if properties.validate(second, base.UNIT, runtime) != pid or second['InvocationID'] != first['InvocationID']:
        raise RuntimeError('unit identity changed; retain intent')
    if base.code(manifest) != code_bytes:
        raise RuntimeError('code changed; retain intent')
    final = base.show(fields)
    if properties.validate(final, base.UNIT, runtime) != pid or final['InvocationID'] != first['InvocationID']:
        raise RuntimeError('unit identity changed before release; retain intent')
    base.save(base.GATE, {'schema': 'fdec313-stage-gate/v1', 'unit': base.UNIT, 'pid': pid,
                          'nonce': nonce, 'manifest': manifest, 'invocation': first['InvocationID']})
    print('Case stage released after live isolation checks.')


def finish(manifest, code_bytes):
    if base.MODE == 'synthetic':
        base.finish(manifest, code_bytes, lifecycle, stage_gate, None)
        return
    intent = json.loads(base.read_private(base.INTENT), object_pairs_hook=base.unique_object)
    if (not isinstance(intent, dict) or set(intent) != {'schema', 'unit', 'manifest', 'nonce'}
            or intent['schema'] != 'fdec313-stage-intent/v1' or intent['unit'] != base.UNIT
            or intent['manifest'] != manifest or not isinstance(intent['nonce'], str)
            or re.fullmatch(r'[0-9a-f]{64}', intent['nonce']) is None):
        raise RuntimeError('case intent differs')
    fields = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus', 'ControlGroup', 'InvocationID')
    state = base.show(fields)
    if state['LoadState'] == 'loaded' and state['ActiveState'] in ('active', 'activating') and state['SubState'] != 'exited':
        print('Case stage is still running.')
        return
    if (state['LoadState'], state['ActiveState'], state['SubState']) in (('not-found', 'inactive', 'dead'), ('loaded', 'inactive', 'dead')):
        unit_state = lifecycle.ABSENT
    elif base.terminal_state_valid(state, state['InvocationID']):
        unit_state = lifecycle.SUCCEEDED
    else:
        unit_state = lifecycle.FAILED
    group = base.cgroup_state(lifecycle)
    if unit_state == lifecycle.FAILED:
        # A terminated worker may have written only part of its records. Preserve
        # the intent and unit; never call that case unrun or silently repeat it.
        path = ROOT / (base.UNIT + '-uncertain.json')
        if not os.path.lexists(path):
            base.save(path, {'schema': 'fdec313-case-uncertain/v1', 'unit': base.UNIT,
                             'phase': 'partial-or-unknown', 'terminal_state': state, 'cgroup_state': group})
        raise RuntimeError('case failed; partial evidence retained')
    gate_data = base.read_private(base.GATE)
    gate = json.loads(gate_data, object_pairs_hook=base.unique_object)
    pid = gate.get('pid')
    invocation = stage_gate.validate(gate_data, base.UNIT, pid, intent['nonce'], manifest)
    receipt_data = base.read_private(base.ARTIFACT)
    case_data = base.read_private(base.ARTIFACT.parent / 'case.json')
    verified = case_records.verify(base.MODE, receipt_data, case_data, pid, intent['nonce'], manifest, invocation, base.sha_file)
    if base.read_private(base.ARTIFACT) != receipt_data or base.read_private(base.ARTIFACT.parent / 'case.json') != case_data:
        raise RuntimeError('case evidence changed')
    common = {'schema': 'fdec313-stage-terminal/v1', 'unit': base.UNIT, 'phase': 'complete',
              'manifest': manifest, 'nonce': intent['nonce'], 'invocation': invocation,
              'artifact_sha256': verified['receipt_sha256'], 'case_sha256': verified['case_sha256'],
              'gate_sha256': hashlib.sha256(gate_data).hexdigest()}
    proof_exists = os.path.lexists(base.PROOF)
    proof_valid = False
    if proof_exists:
        proof = json.loads(base.read_private(base.PROOF), object_pairs_hook=base.unique_object)
        proof_valid = (isinstance(proof, dict) and set(proof) == set(common) | {'terminal_state', 'cgroup_state'}
                       and all(proof.get(key) == value for key, value in common.items())
                       and proof['cgroup_state'] in (lifecycle.CGROUP_ABSENT, lifecycle.CGROUP_EMPTY)
                       and base.terminal_state_valid(proof['terminal_state'], invocation)
                       and (unit_state != lifecycle.SUCCEEDED or proof['terminal_state'] == state))
    valid_artifact = unit_state != lifecycle.SUCCEEDED or state['InvocationID'] == invocation
    decision = lifecycle.finish_decision(unit_state, True, proof_exists, proof_valid, valid_artifact,
                                         base.code(manifest) == code_bytes, group)
    if decision == 'write-proof':
        base.save(base.PROOF, dict(common, terminal_state=state, cgroup_state=group))
        decision = 'stop-unit'
    if decision == 'stop-unit':
        if base.systemctl('stop', base.UNIT + '.service').returncode != 0:
            raise RuntimeError('unit stop uncertain')
        if base.cgroup_state(lifecycle) not in (lifecycle.CGROUP_ABSENT, lifecycle.CGROUP_EMPTY):
            raise RuntimeError('case cgroup still active')
        decision = 'clear-intent'
    if decision == 'clear-intent':
        base.INTENT.unlink()
        directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        print('Case stage reconciled.')
        return
    raise RuntimeError('case stage remains uncertain')


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or len(sys.argv) != 4 or sys.argv[1] not in ('start', 'finish'):
        raise RuntimeError('invalid controller request')
    if (sys.version_info[:2] != (3, 13) or Path(sys.executable).resolve(strict=True) != base.PYTHON_REAL
            or Path(__file__).resolve(strict=True) != CODE / 'case_controller.py'):
        raise RuntimeError('controller interpreter or path differs')
    action, mode, manifest = sys.argv[1:]
    configure(mode)
    base.verify_python()
    code_bytes = base.code(manifest)
    fd = os.open(ROOT / 'launcher.lock', os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'r+b') as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600:
            raise RuntimeError('invalid stage lock')
        fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        (launch if action == 'start' else finish)(manifest, code_bytes)


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('Case controller refused or requires reconciliation.', file=sys.stderr)
        raise SystemExit(1)
