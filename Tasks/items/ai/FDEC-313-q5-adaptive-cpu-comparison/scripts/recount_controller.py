#!/usr/bin/env python3
"""One-shot controller for a synthetic probe and private case recount."""
import fcntl
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path
import case_aggregate
import case_controller as cases
import recount_driver
import stage_gate
import strict_parser

base = cases.base
lifecycle = cases.lifecycle
ROOT = base.ROOT
CODE = ROOT / 'recount-launcher-code-v2'
ORIGINAL_PROFILES = dict(cases.PROFILES)
FILES = cases.FILES | frozenset({'recount_controller.py', 'recount_service.py', 'recount_driver.py',
                                 'case_aggregate.py', 'case_recount.py', 'independent_recount.py'})
PROFILES = {'synthetic': ('fdec313-recount-preflight-v2', ROOT / 'recount-synthetic-v2.json'),
            'recount': (recount_driver.UNIT, recount_driver.DESTINATION / 'stage-completion.json')}


def configure(mode):
    cases.CODE, cases.FILES, cases.PROFILES, cases.MODES = CODE, FILES, PROFILES, ('recount',)
    cases.configure(mode)
    bootstrap = base.BOOTSTRAP.replace("code=root/'case-launcher-code-v1'", "code=root/'recount-launcher-code-v2'")
    bootstrap = bootstrap.replace('import case_service\n', 'import recount_service\n')
    bootstrap = bootstrap.replace('Path(case_service.__file__)', 'Path(recount_service.__file__)')
    bootstrap = bootstrap.replace("code/'case_service.py'", "code/'recount_service.py'")
    bootstrap = bootstrap.replace('case_service.private_prepare', 'recount_service.private_prepare')
    bootstrap = bootstrap.replace('case_service.main', 'recount_service.main')
    base.BOOTSTRAP = bootstrap


def verify_prior_cases():
    saved = cases.PROFILES
    cases.PROFILES = ORIGINAL_PROFILES
    try:
        for mode in ('deny', 'small', 'large', 'adaptive', 'long'):
            unit = ORIGINAL_PROFILES[mode][0]
            if os.path.lexists(ROOT / (unit + '-intent.json')):
                raise RuntimeError('case intent remains')
            state = base.show(('LoadState', 'ActiveState', 'SubState', 'ControlGroup'), unit)
            if (state['LoadState'] not in ('loaded', 'not-found')
                    or (state['ActiveState'], state['SubState'], state['ControlGroup']) != ('inactive', 'dead', '')):
                raise RuntimeError('case unit is not stopped')
            if base.cgroup_state(lifecycle, unit) not in (lifecycle.CGROUP_ABSENT, lifecycle.CGROUP_EMPTY):
                raise RuntimeError('case cgroup is not quiescent')
            cases.verified_case(mode, recount_driver.CASE_MANIFEST)
    finally:
        cases.PROFILES = saved


def finish(manifest, code_bytes):
    if base.MODE == 'synthetic':
        base.finish(manifest, code_bytes, lifecycle, stage_gate, None)
        return
    intent = json.loads(base.read_private(base.INTENT), object_pairs_hook=base.unique_object)
    if (not isinstance(intent, dict) or set(intent) != {'schema', 'unit', 'manifest', 'nonce'}
            or intent['schema'] != 'fdec313-stage-intent/v1' or intent['unit'] != base.UNIT
            or intent['manifest'] != manifest or not isinstance(intent['nonce'], str)
            or re.fullmatch(r'[0-9a-f]{64}', intent['nonce']) is None):
        raise RuntimeError('recount intent differs')
    fields = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus', 'ControlGroup', 'InvocationID')
    state = base.show(fields)
    if state['LoadState'] == 'loaded' and state['ActiveState'] in ('active', 'activating') and state['SubState'] != 'exited':
        print('Recount stage is still running.')
        return
    if (state['LoadState'], state['ActiveState'], state['SubState']) in (('not-found', 'inactive', 'dead'), ('loaded', 'inactive', 'dead')):
        unit_state = lifecycle.ABSENT
    elif base.terminal_state_valid(state, state['InvocationID']):
        unit_state = lifecycle.SUCCEEDED
    else:
        unit_state = lifecycle.FAILED
    group = base.cgroup_state(lifecycle)
    if unit_state == lifecycle.FAILED:
        path = ROOT / (base.UNIT + '-uncertain.json')
        if not os.path.lexists(path):
            base.save(path, {'schema': 'fdec313-recount-uncertain/v1', 'unit': base.UNIT,
                             'phase': 'partial-or-unknown', 'terminal_state': state, 'cgroup_state': group})
        raise RuntimeError('recount failed; retain partial evidence')
    verify_prior_cases()
    gate_data = base.read_private(base.GATE)
    gate = json.loads(gate_data, object_pairs_hook=base.unique_object)
    pid = gate.get('pid')
    invocation = stage_gate.validate(gate_data, base.UNIT, pid, intent['nonce'], manifest)
    receipt_data = base.read_private(base.ARTIFACT)
    receipt = json.loads(receipt_data, object_pairs_hook=base.unique_object)
    evidence_path = base.ARTIFACT.parent / 'recount.json'
    evidence_data = base.read_private(evidence_path)
    digest = hashlib.sha256(evidence_data).hexdigest()
    expected_receipt = {'schema': 'fdec313-recount-completion/v1', 'phase': 'complete',
                        'unit': base.UNIT, 'pid': pid, 'nonce': intent['nonce'],
                        'manifest': manifest, 'invocation': invocation, 'recount_sha256': digest}
    if receipt != expected_receipt:
        raise RuntimeError('recount receipt differs')
    evidence = json.loads(evidence_data, object_pairs_hook=base.unique_object)
    fields = {'schema', 'phase', 'unit', 'pid', 'nonce', 'manifest', 'invocation', 'case_manifest',
              'private_aggregate', 'independent_aggregate', 'public_candidate', 'independent_public', 'parser_files'}
    if (not isinstance(evidence, dict) or set(evidence) != fields
            or evidence['schema'] != 'fdec313-private-recount/v1' or evidence['phase'] != 'complete'
            or evidence['unit'] != base.UNIT or evidence['pid'] != pid or evidence['nonce'] != intent['nonce']
            or evidence['manifest'] != manifest or evidence['invocation'] != invocation
            or evidence['case_manifest'] != recount_driver.CASE_MANIFEST
            or evidence['parser_files'] != strict_parser.FILES
            or case_aggregate.public_summary(evidence['private_aggregate']) != evidence['public_candidate']
            or not recount_driver.included(evidence['private_aggregate'], evidence['independent_aggregate'])
            or not recount_driver.included(evidence['public_candidate'], evidence['independent_public'])):
        raise RuntimeError('recount evidence differs')
    for name, expected in strict_parser.FILES.items():
        if base.sha_file(recount_driver.DESTINATION / 'strict-parser' / 'fdemailclassifier' / name) != expected:
            raise RuntimeError('recount parser differs')
    for path, data in ((base.GATE, gate_data), (base.ARTIFACT, receipt_data), (evidence_path, evidence_data)):
        if base.read_private(path) != data:
            raise RuntimeError('recount proof changed')
    common = {'schema': 'fdec313-stage-terminal/v1', 'unit': base.UNIT, 'phase': 'complete',
              'manifest': manifest, 'nonce': intent['nonce'], 'invocation': invocation,
              'artifact_sha256': hashlib.sha256(receipt_data).hexdigest(), 'recount_sha256': digest,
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
            raise RuntimeError('recount unit stop uncertain')
        if base.cgroup_state(lifecycle) not in (lifecycle.CGROUP_ABSENT, lifecycle.CGROUP_EMPTY):
            raise RuntimeError('recount cgroup remains active')
        decision = 'clear-intent'
    if decision == 'clear-intent':
        base.INTENT.unlink()
        directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        print('Recount stage reconciled.')
        return
    raise RuntimeError('recount remains uncertain')


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or len(sys.argv) != 4 or sys.argv[1] not in ('start', 'finish'):
        raise RuntimeError('invalid recount controller request')
    if (sys.version_info[:2] != (3, 13) or Path(sys.executable).resolve(strict=True) != base.PYTHON_REAL
            or Path(__file__).resolve(strict=True) != CODE / 'recount_controller.py'):
        raise RuntimeError('recount controller interpreter or path differs')
    action, mode, manifest = sys.argv[1:]
    configure(mode)
    base.verify_python()
    code_bytes = base.code(manifest)
    fd = os.open(ROOT / 'launcher.lock', os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'r+b') as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600:
            raise RuntimeError('invalid controller lock')
        fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == 'start':
            if mode == 'recount':
                verify_prior_cases()
            cases.launch(manifest, code_bytes)
        else:
            finish(manifest, code_bytes)


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('Recount controller refused or requires reconciliation.', file=sys.stderr)
        raise SystemExit(1)
