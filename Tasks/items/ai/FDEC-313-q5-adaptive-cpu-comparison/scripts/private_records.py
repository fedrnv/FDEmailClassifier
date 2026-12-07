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
