#!/usr/bin/env python3
"""One fixed synthetic test against the task-owned installed technical wheel."""
import os
from pathlib import Path
import sys
import unittest

import fdemailclassifier as fdec
from fdemailclassifier import _native

ROOT = Path('/root/fdec032-quantized-python-20261207')
ENVIRONMENT = ROOT / 'wheel-test-env-technical-v1'
CASES = {
    'security': 'test_technical_security_profile_starts_and_classifies',
    'fork': 'test_technical_session_rejects_inherited_use_after_fork',
    **{str(i): 'test_technical_profile_starts' for i in range(1, 8)},
}


def main():
    case = os.environ.get('FDEC_TEST_CASE')
    if (case not in CASES or sys.flags.optimize != 0
            or not Path(fdec.__file__).resolve().is_relative_to(ENVIRONMENT)
            or not Path(_native.__file__).resolve().is_relative_to(ENVIRONMENT)):
        raise RuntimeError('invalid installed technical test environment')
    if case.isdigit():
        # A single value selects both the log and the actual tested role mask.
        os.environ['FDEC_TEST_PROFILE_MASK'] = case
    else:
        os.environ.pop('FDEC_TEST_PROFILE_MASK', None)
    tests = ROOT / 'source-v1/bindings/python/tests'
    sys.path.insert(0, str(tests))
    suite = unittest.defaultTestLoader.loadTestsFromName('test_quantized.NativeInputTests.' + CASES[case])
    path = ROOT / 'python-technical-v1' / ('verified-v2-' + case + '.log')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as log:
        log.write('case=' + case + '\n')
        if case.isdigit():
            log.write('profile_mask=' + os.environ['FDEC_TEST_PROFILE_MASK'] + '\n')
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    if result.testsRun != 1 or result.skipped or not result.wasSuccessful():
        raise RuntimeError('technical case did not pass exactly once')


if __name__ == '__main__':
    main()
