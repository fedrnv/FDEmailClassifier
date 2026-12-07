#!/usr/bin/env python3
"""Fail closed when the random-model preflight misses an actual role."""
import json
import re
import sys
from pathlib import Path


def one_test(log, name):
    return (len(re.findall(r'^test result: ok\. 1 passed; 0 failed;', log, re.M)) == 1
            and len(re.findall(r'^running 1 test$', log, re.M)) == 1
            and len(re.findall(rf'^test [^\n]*::{name} \.\.\.', log, re.M)) == 1)


def check_cache(log):
    for role in (0, 1, 2):
        caches = re.findall(rf'^FDEC313 cache role={role} flags=(-?\d+) ubatch=(\d+)$', log, re.M)
        if len(caches) != 1 or len(re.findall(rf'^FDEC313 cache role={role}\b.*$', log, re.M)) != 1:
            raise ValueError('technical cache observation missing or duplicated')
        flags, microbatch = map(int, caches[0])
        if flags < 0 or flags & 3 or flags & 24 != 24 or microbatch != 512:
            raise ValueError('technical cache or microbatch differs')


def check(general, security, records):
    if not one_test(general, 'fdec313_adaptive_context_probe') or not one_test(security, 'fdec313_q5_security_preflight'):
        raise ValueError('technical test did not execute exactly once')
    if len(records) != 3 or records[0].get('kind') != 'start' or records[-1] != {
        'kind': 'complete', 'requests': 1, 'snapshot_released': True,
    }:
        raise ValueError('technical records incomplete')
    if (records[0].get('mode') != 'technical' or records[0].get('stub') is not False
            or records[0].get('context') != 2048 or records[0].get('mask') != 7
            or records[1].get('kind') != 'request' or records[1].get('index') != 0
            or records[1].get('native_decode_calls') != 2
            or records[1].get('outcome') != 'error'
            or records[1].get('error') != 'wait:Runtime(ClassificationFailed)'
            or 'result' in records[1]):
        raise ValueError('technical worker record invalid')
    check_cache(general)
    check_cache(security)
    for role in (0, 1):
        guards = re.findall(rf'^FDEC313 guard role={role} general=(\d+) tokens=(-?\d+) capacity=(\d+)$', general, re.M)
        if (not guards or len(guards) != len(re.findall(rf'^FDEC313 guard role={role}\b.*$', general, re.M))
                or any(kind != '1' or capacity != '2048' or not 0 < int(tokens) <= int(capacity) for kind, tokens, capacity in guards)):
            raise ValueError('general guard missing')
        if (re.findall(rf'^FDEC313 decode role={role} kind=general status=(-?\d+)$', general, re.M) != ['0']
                or len(re.findall(rf'^FDEC313 decode role={role}\b.*$', general, re.M)) != 1):
            raise ValueError('general decode incomplete')
        outcomes = re.findall(rf'^FDEC313 role={role} kind=general outcome=(\w+) status=(\w+) attempts=(\d+)$', general, re.M)
        if (outcomes != [('SafeFallback', 'Abstained', '1')]
                or len(re.findall(rf'^FDEC313 role={role}\b.*$', general, re.M)) != 1):
            raise ValueError('random worker failure is not accounted for')
    security_status = re.findall(r'^FDEC313 decode role=2 kind=security status=(-?\d+) tokens=(\d+) context=(\d+)$', security, re.M)
    security_guards = re.findall(r'^FDEC313 guard role=2 general=0 tokens=(\d+) capacity=(\d+)$', security, re.M)
    if (not security_guards
            or len(security_guards) != len(re.findall(r'^FDEC313 guard role=2\b.*$', security, re.M))
            or any(capacity != '512' or not 0 < int(tokens) <= int(capacity) for tokens, capacity in security_guards)
            or not security_status or any(status != '0' or context != '512' or not 0 < int(tokens) <= int(context) for status, tokens, context in security_status)
            or len(security_status) != len(re.findall(r'^FDEC313 decode role=2\b.*$', security, re.M))):
        raise ValueError('security guard or decode incomplete')


def main():
    if len(sys.argv) != 4:
        raise ValueError('expected two logs and one result record')
    general = Path(sys.argv[1]).read_text(encoding='utf-8', errors='strict')
    security = Path(sys.argv[2]).read_text(encoding='utf-8', errors='strict')
    records = [json.loads(line) for line in Path(sys.argv[3]).read_bytes().splitlines()]
    check(general, security, records)
    print('Technical general and security paths accounted for.')


if __name__ == '__main__':
    main()
