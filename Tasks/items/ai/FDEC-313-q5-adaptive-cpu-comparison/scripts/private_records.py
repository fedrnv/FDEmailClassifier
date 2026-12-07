#!/usr/bin/env python3
"""Validate private preparation records without printing their contents."""
import hashlib
import json
import re


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate private record field')
        result[key] = value
    return result


def verify_preparation(proof_data, guard_data, corpus_data, expected_state, expected_guard):
    if not all(isinstance(value, bytes) for value in (proof_data, guard_data, corpus_data)):
        raise ValueError('private preparation data must be bytes')
    if not isinstance(expected_state, dict) or not isinstance(expected_guard, bytes):
        raise ValueError('invalid private source state')
    if guard_data != expected_guard:
        raise ValueError('private guard source differs')
    proof = json.loads(proof_data, object_pairs_hook=unique_object)
    fields = {'schema', 'phase', 'inputs', 'guard_sha256', 'corpus_sha256'}
    if (not isinstance(proof, dict) or set(proof) != fields
            or proof['schema'] != 'fdec313-private-preparation/v1' or proof['phase'] != 'complete'
            or proof['inputs'] != expected_state):
        raise ValueError('private preparation identity differs')
    for name, data in (('guard_sha256', guard_data), ('corpus_sha256', corpus_data)):
        value = proof[name]
        if (not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{64}', value) is None
                or hashlib.sha256(data).hexdigest() != value):
            raise ValueError('private preparation data differs')
    if expected_state.get('corpus_sha256') != proof['corpus_sha256']:
        raise ValueError('private corpus source differs')
    return hashlib.sha256(proof_data).hexdigest()


def verify_receipt(receipt_data, proof_data, guard_data, corpus_data,
                   unit, pid, nonce, manifest, invocation):
    """Check receipt and file consistency; source revalidation belongs to the unit."""
    if not isinstance(receipt_data, bytes) or len(receipt_data) > 4096:
        raise ValueError('invalid private receipt')
    if (not isinstance(unit, str) or re.fullmatch(r'fdec313-[a-z0-9-]{1,60}', unit) is None
            or type(pid) is not int or not 1 < pid <= 4294967295
            or any(not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{64}', value) is None
                   for value in (nonce, manifest))
            or not isinstance(invocation, str) or re.fullmatch(r'[0-9a-f]{32}', invocation) is None):
        raise ValueError('invalid private receipt identity')
    proof = json.loads(proof_data, object_pairs_hook=unique_object)
    if not isinstance(proof, dict) or not isinstance(proof.get('inputs'), dict):
        raise ValueError('invalid private preparation')
    preparation_sha = verify_preparation(proof_data, guard_data, corpus_data, proof['inputs'], guard_data)
    receipt = json.loads(receipt_data, object_pairs_hook=unique_object)
    expected = {'schema': 'fdec313-private-stage-completion/v1', 'phase': 'complete',
                'unit': unit, 'pid': pid, 'nonce': nonce, 'manifest': manifest,
                'invocation': invocation, 'preparation_sha256': preparation_sha}
    if not isinstance(receipt, dict) or receipt != expected or type(receipt.get('pid')) is not int:
        raise ValueError('private receipt identity differs')
    return {'receipt_sha256': hashlib.sha256(receipt_data).hexdigest(),
            'preparation_sha256': preparation_sha}
