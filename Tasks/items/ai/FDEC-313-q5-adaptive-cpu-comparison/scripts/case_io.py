#!/usr/bin/env python3
"""Read a bounded JSONL prefix without silently discarding partial records."""
import json
import math

MAX_BYTES = 2 * 1024 * 1024
MAX_RECORDS = 26
MAX_DEPTH = 64
MAX_NODES = 100000


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate record field')
        result[key] = value
    return result


def reject_constant(_value):
    raise ValueError('non-finite JSON value')


def validate_tree(value):
    stack = [(value, 0)]
    count = 0
    while stack:
        item, depth = stack.pop()
        count += 1
        if count > MAX_NODES or depth > MAX_DEPTH:
            raise ValueError('case record is too complex')
        if isinstance(item, dict):
            if count + len(stack) + len(item) > MAX_NODES:
                raise ValueError('case record is too complex')
            stack.extend((child, depth + 1) for child in item.values())
        elif isinstance(item, list):
            if count + len(stack) + len(item) > MAX_NODES:
                raise ValueError('case record is too complex')
            stack.extend((child, depth + 1) for child in item)
        elif isinstance(item, float) and not math.isfinite(item):
            raise ValueError('non-finite JSON number')


def parse_prefix(data):
    if not isinstance(data, bytes) or len(data) > MAX_BYTES:
        raise ValueError('invalid case record size')
    lines = data.split(b'\n')
    trailing = bool(lines[-1])
    complete_lines = lines[:-1]
    records = []
    invalid = False
    for index, line in enumerate(complete_lines):
        if index >= MAX_RECORDS or not line:
            invalid = True
            break
        try:
            item = json.loads(line.decode('utf-8', errors='strict'), object_pairs_hook=unique, parse_constant=reject_constant)
            validate_tree(item)
        except (ValueError, UnicodeDecodeError, RecursionError):
            invalid = True
            break
        if not isinstance(item, dict):
            invalid = True
            break
        records.append(item)
    return {'records': records, 'invalid': invalid, 'trailing_partial': trailing,
            'complete_lines': len(complete_lines)}


def account_prefix(mode, data, log, corpus, strict_parse, accountant):
    """Retain validated prefixes but never pair a malformed or partial file."""
    parsed = parse_prefix(data)
    report, private_results = accountant(mode, parsed['records'], log, corpus, strict_parse)
    if not isinstance(report, dict) or not isinstance(private_results, dict):
        raise ValueError('invalid case accountant response')
    report['record_file_invalid'] = parsed['invalid']
    report['record_file_trailing_partial'] = parsed['trailing_partial']
    report['record_file_complete_lines'] = parsed['complete_lines']
    if parsed['invalid'] or parsed['trailing_partial']:
        report['case_complete'] = False
        report['pairing_eligible'] = False
        report['full_path_pairing_eligible'] = False
    return report, private_results
