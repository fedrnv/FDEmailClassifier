#!/usr/bin/env python3
"""Accept only the expected single random-fixture Rust denial test."""
import json
import os
import re
import sys
from pathlib import Path

NAME = 'models::selected::tests::shared_binding_tests::quantized_native_tests::q5_shared_roles_open_but_deny_unqualified_operations'


def parse(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    roles = [0, 1, 0, 1, 2, 0, 2, 1, 2, 0, 1, 2]
    cache = [f'FDEC313 cache role={role} flags=28 ubatch=512' for role in roles]
    if (len(lines) != 16 or lines[0] != 'running 1 test'
            or lines[1] != f'test {NAME} ...' or lines[2:14] != cache or lines[14] != 'ok'
            or re.fullmatch(r'test result: ok\. 1 passed; 0 failed; 0 ignored; 0 measured; \d+ filtered out; finished in [0-9.]+s', lines[15]) is None):
        raise ValueError('denial test did not complete exactly once')
    return {'schema': 'fdec313-random-q5-default-denial/v1', 'phase': 'complete',
            'tests': 1, 'passed': 1, 'failed': 0, 'ignored': 0}


def main():
    if len(sys.argv) != 3:
        raise ValueError('invalid parser request')
    result = parse(Path(sys.argv[1]).read_text(encoding='utf-8'))
    fd = os.open(sys.argv[2], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(result, file, sort_keys=True, separators=(',', ':'))
        file.flush()
        os.fsync(file.fileno())


if __name__ == '__main__':
    main()
