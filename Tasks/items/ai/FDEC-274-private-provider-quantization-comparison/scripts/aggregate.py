#!/usr/bin/env python3
"""Parse protected native outputs with the shipped strict parser; print totals only."""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path('/root/fdec274-provider-v2-20261205')
PACKAGE = Path('/root/fdec272-release-20261205/source/bindings/python/python')
NATIVE_SHA = '142f60f9cda494ea162a4999709e5f6e97481bee69a62ed024ccb21e3a7f34a9'
INIT_SHA = '051668acdd1adfc14fe1ea0fa9159d7f914fa9a11bbf8f9f7c42fbe061d94b9a'


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


if (sha(PACKAGE / 'fdemailclassifier/_native.so') != NATIVE_SHA or
        sha(PACKAGE / 'fdemailclassifier/__init__.py') != INIT_SHA):
    raise RuntimeError('strict parser identity mismatch')
sys.path.insert(0, str(PACKAGE))
import fdemailclassifier  # noqa: E402
if (Path(fdemailclassifier.__file__).resolve() != (PACKAGE / 'fdemailclassifier/__init__.py').resolve() or
        Path(fdemailclassifier._native.__file__).resolve() != (PACKAGE / 'fdemailclassifier/_native.so').resolve() or
        any(name.startswith('_synthetic_') for name in dir(fdemailclassifier._native))):
    raise RuntimeError('unexpected strict parser module')
parse_result = fdemailclassifier.parse_result


def records(role, variant, corpus_sha):
    case = role + '-' + variant
    report = json.loads((ROOT / (case + '.json')).read_bytes())
    path = ROOT / (case + '.bin')
    if report['corpus_sha256'] != corpus_sha or report['output_sha256'] != sha(path):
        raise RuntimeError('case identity mismatch')
    data = path.read_bytes()
    if len(data) < 12 or data[:8] != b'FDGEN01\0' or struct.unpack_from('<I', data, 8)[0] != 16:
        raise RuntimeError('bad result header')
    offset, results = 12, []
    for _ in range(16):
        if offset + 12 > len(data):
            raise RuntimeError('short result')
        code, ended, length = struct.unpack_from('<iII', data, offset)
        offset += 12
        if length > 16384 or offset + length > len(data) or ended not in (0, 1):
            raise RuntimeError('bad result length or completion')
        raw = data[offset:offset + length]
        offset += length
        value = None
        reason = 'native_error' if code else 'unfinished' if not ended else 'invalid_schema'
        if code == 0 and ended == 1:
            try:
                value = parse_result(raw.decode('utf-8', errors='strict'))
                reason = 'valid'
            except (UnicodeError, ValueError):
                pass
        results.append((reason, value))
    if offset != len(data):
        raise RuntimeError('trailing result data')
    return results


def main():
    corpus_sha = (ROOT / 'corpus.sha256').read_text(encoding='ascii').strip()
    if sha(ROOT / 'corpus.bin') != corpus_sha:
        raise RuntimeError('corpus changed')
    all_results = {(role, fmt): records(role, fmt, corpus_sha)
                   for role in ('provider_833', 'provider_1234') for fmt in ('F16', 'Q8', 'Q4')}
    aggregate = {'cases': {}, 'comparisons': {}}
    for (role, fmt), results in all_results.items():
        aggregate['cases'][role + '-' + fmt] = {key: sum(reason == key for reason, _ in results)
                                                 for key in ('valid', 'invalid_schema', 'unfinished', 'native_error')}
    for role in ('provider_833', 'provider_1234'):
        base = all_results[(role, 'F16')]
        for fmt in ('Q8', 'Q4'):
            paired = [(a, b) for (_, a), (_, b) in zip(base, all_results[(role, fmt)]) if a is not None and b is not None]
            aggregate['comparisons'][role + '-' + fmt] = {
                'paired_valid': len(paired),
                'topics_equal': sum(set(a['topics']) == set(b['topics']) for a, b in paired),
                'priority_equal': sum(a['priority'] == b['priority'] for a, b in paired),
                'action_equal': sum(a['suggested_action'] == b['suggested_action'] for a, b in paired),
                'status_equal': sum(a['status'] == b['status'] for a, b in paired),
                'whole_equal': sum(a == b for a, b in paired),
            }
    print(json.dumps(aggregate, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
