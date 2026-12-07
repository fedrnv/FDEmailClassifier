#!/usr/bin/env python3
"""Validate one exact adaptive-worker Rust test and its terminal summary."""
import re
import sys
from pathlib import Path

PREFIX = 'models::selected::tests::shared_binding_tests::quantized_native_tests::worker_tests::'
NAMES = (
    'shared_worker_adaptive_retries_and_restores_across_profiles',
    'shared_worker_adaptive_retries_only_native_context_once',
    'shared_worker_adaptive_rejects_status_change_and_failed_restore',
    'shared_worker_adaptive_cancellation_retains_resources_during_reopen',
    'shared_worker_adaptive_deadline_retains_resources_during_reopen',
    'shared_worker_adaptive_rejects_clock_and_floor_rollback',
    'shared_worker_adaptive_cancel_after_native_open_releases_everything',
    'shared_worker_adaptive_reopen_failure_closes_worker',
    'shared_worker_adaptive_rejects_unbounded_or_nonincreasing_context',
)


def parse(text, name):
    if name not in NAMES:
        raise ValueError('unknown adaptive control')
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    headers = [i for i, line in enumerate(lines) if line.startswith('test ') and not line.startswith('test result:')]
    summaries = [i for i, line in enumerate(lines) if line.startswith('test result:')]
    if (len(headers) != 1 or len(summaries) != 1 or lines.count('running 1 test') != 1
            or summaries[0] != len(lines) - 1 or headers[0] <= lines.index('running 1 test')
            or headers[0] >= summaries[0]):
        raise ValueError('invalid test inventory')
    header = lines[headers[0]]
    prefix = f'test {PREFIX}{name} ...'
    if header not in (prefix, prefix + ' ok'):
        raise ValueError('unexpected test identity or status')
    if header == prefix and lines[summaries[0] - 1] != 'ok':
        raise ValueError('test did not finish successfully')
    if any('FAILED' in line or 'panicked at' in line for line in lines):
        raise ValueError('test reported failure')
    if re.fullmatch(r'test result: ok\. 1 passed; 0 failed; 0 ignored; 0 measured; \d+ filtered out; finished in [0-9.]+s', lines[-1]) is None:
        raise ValueError('invalid test summary')
    return True


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(1)
    parse(Path(sys.argv[2]).read_text(encoding='utf-8'), sys.argv[1])
