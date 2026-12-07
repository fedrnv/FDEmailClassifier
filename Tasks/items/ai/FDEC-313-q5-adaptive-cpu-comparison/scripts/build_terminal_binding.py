#!/usr/bin/env python3
"""Validate the retained paired-build chain before a selected comparison."""
import hashlib
import json
import re
import build_records
import private_records
import stage_gate

UNIT = 'fdec313-private-build-v1'
MANIFEST = 'cd8c6c23247cbffff627c95b0b7734dadadd1ffce5df99a4153c7ddf936ca96b'


def verify(gate_data, receipt_data, build_data, terminal_data, expected_inputs, expected_terminal_sha):
    if (not isinstance(expected_terminal_sha, str) or re.fullmatch(r'[0-9a-f]{64}', expected_terminal_sha) is None
            or hashlib.sha256(terminal_data).hexdigest() != expected_terminal_sha):
        raise ValueError('build terminal identity differs')
    gate = json.loads(gate_data, object_pairs_hook=private_records.unique_object)
    if not isinstance(gate, dict):
        raise ValueError('invalid build gate')
    pid, nonce = gate.get('pid'), gate.get('nonce')
    invocation = stage_gate.validate(gate_data, UNIT, pid, nonce, MANIFEST)
    receipt = build_records.verify(receipt_data, build_data, pid, nonce, MANIFEST, invocation, expected_inputs)
    terminal = json.loads(terminal_data, object_pairs_hook=private_records.unique_object)
    common = {'schema': 'fdec313-stage-terminal/v1', 'unit': UNIT, 'phase': 'complete',
              'manifest': MANIFEST, 'nonce': nonce, 'invocation': invocation,
              'artifact_sha256': receipt['receipt_sha256'], 'build_sha256': receipt['build_sha256'],
              'gate_sha256': hashlib.sha256(gate_data).hexdigest()}
    if (not isinstance(terminal, dict) or set(terminal) != set(common) | {'terminal_state', 'cgroup_state'}
            or any(terminal.get(key) != value for key, value in common.items())
            or terminal['cgroup_state'] not in ('absent', 'empty')):
        raise ValueError('build terminal proof differs')
    state = terminal['terminal_state']
    fields = {'LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode',
              'ExecMainStatus', 'ControlGroup', 'InvocationID'}
    if (not isinstance(state, dict) or set(state) != fields
            or (state['LoadState'], state['ActiveState'], state['SubState'], state['Result'],
                state['ExecMainCode'], state['ExecMainStatus']) != ('loaded', 'active', 'exited', 'success', '1', '0')
            or state['ControlGroup'] not in ('', '/system.slice/' + UNIT + '.service')
            or state['InvocationID'] != invocation):
        raise ValueError('build terminal state differs')
    return {'build_sha256': receipt['build_sha256'], 'terminal_sha256': expected_terminal_sha,
            'artifacts': receipt['artifacts'], 'system_tools': receipt['system_tools']}
