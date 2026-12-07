#!/usr/bin/env python3
"""Validate the retained private-preparation chain using supplied private bytes.

The caller must authenticate file paths, the exact source manifest, current
source state and reconstructed guard. Nothing returned here is public evidence.
"""
import hashlib
import json
import re
import private_records
import stage_gate

UNIT = 'fdec313-private-prepare-v1'


def verify(gate_data, receipt_data, preparation_data, guard_data, corpus_data,
           terminal_data, expected_manifest, expected_state, expected_guard, expected_terminal_sha):
    if (not isinstance(expected_terminal_sha, str) or re.fullmatch(r'[0-9a-f]{64}', expected_terminal_sha) is None
            or hashlib.sha256(terminal_data).hexdigest() != expected_terminal_sha):
        raise ValueError('private terminal identity differs')
    gate = json.loads(gate_data, object_pairs_hook=private_records.unique_object)
    if not isinstance(gate, dict):
        raise ValueError('invalid private gate')
    pid, nonce = gate.get('pid'), gate.get('nonce')
    invocation = stage_gate.validate(gate_data, UNIT, pid, nonce, expected_manifest)
    preparation_sha = private_records.verify_preparation(preparation_data, guard_data, corpus_data,
                                                         expected_state, expected_guard)
    receipt = private_records.verify_receipt(receipt_data, preparation_data, guard_data, corpus_data,
                                             UNIT, pid, nonce, expected_manifest, invocation)
    proof = json.loads(terminal_data, object_pairs_hook=private_records.unique_object)
    common = {'schema': 'fdec313-stage-terminal/v1', 'unit': UNIT, 'phase': 'complete',
              'manifest': expected_manifest, 'nonce': nonce, 'invocation': invocation,
              'artifact_sha256': receipt['receipt_sha256'], 'preparation_sha256': preparation_sha,
              'gate_sha256': hashlib.sha256(gate_data).hexdigest()}
    if (not isinstance(proof, dict) or set(proof) != set(common) | {'terminal_state', 'cgroup_state'}
            or any(proof.get(key) != value for key, value in common.items())
            or proof['cgroup_state'] not in ('absent', 'empty')):
        raise ValueError('private terminal proof differs')
    state = proof['terminal_state']
    required = {'LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode',
                'ExecMainStatus', 'ControlGroup', 'InvocationID'}
    if (not isinstance(state, dict) or set(state) != required
            or (state['LoadState'], state['ActiveState'], state['SubState'], state['Result'],
                state['ExecMainCode'], state['ExecMainStatus']) != ('loaded', 'active', 'exited', 'success', '1', '0')
            or state['ControlGroup'] not in ('', '/system.slice/' + UNIT + '.service')
            or state['InvocationID'] != invocation):
        raise ValueError('private unit terminal state differs')
    return {'preparation_sha256': preparation_sha,
            'terminal_sha256': hashlib.sha256(terminal_data).hexdigest()}
