#!/usr/bin/env python3
"""Bounded, process-specific release gate for a private isolated stage."""
import json
import re
import time


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate gate field')
        result[key] = value
    return result


def validate(data, unit, pid, nonce, manifest):
    if not isinstance(unit, str) or re.fullmatch(r'fdec313-[a-z0-9-]{1,60}', unit) is None:
        raise ValueError('invalid stage unit')
    if type(pid) is not int or not 1 < pid <= 4294967295:
        raise ValueError('invalid stage pid')
    if any(not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{64}', value) is None for value in (nonce, manifest)):
        raise ValueError('invalid stage identity')
    if not isinstance(data, bytes) or len(data) > 2048:
        raise ValueError('invalid gate size')
    record = json.loads(data, object_pairs_hook=unique_object)
    if (not isinstance(record, dict)
            or set(record) != {'schema', 'unit', 'pid', 'nonce', 'manifest', 'invocation'}
            or record['schema'] != 'fdec313-stage-gate/v1'
            or record['unit'] != unit or type(record['pid']) is not int or record['pid'] != pid
            or record['nonce'] != nonce or record['manifest'] != manifest
            or not isinstance(record['invocation'], str)
            or re.fullmatch(r'[0-9a-f]{32}', record['invocation']) is None):
        raise ValueError('stage gate does not match the live process')
    return record['invocation']


def wait(read, unit, pid, nonce, manifest, timeout, clock=time.monotonic, sleep=time.sleep):
    """Poll only for absence; malformed or inaccessible gates fail immediately."""
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not 0 < timeout <= 60:
        raise ValueError('invalid gate timeout')
    deadline = clock() + timeout
    while True:
        try:
            data = read()
        except FileNotFoundError:
            remaining = deadline - clock()
            if remaining <= 0:
                raise TimeoutError('stage gate did not arrive')
            sleep(min(0.1, remaining))
            continue
        if clock() >= deadline:
            raise TimeoutError('stage gate arrived too late')
        return validate(data, unit, pid, nonce, manifest)
