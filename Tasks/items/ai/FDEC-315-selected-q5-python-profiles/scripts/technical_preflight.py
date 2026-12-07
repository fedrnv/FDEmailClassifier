#!/usr/bin/env python3
"""Exercise the installed Python path with random weights and public test keys."""
import hashlib
import os
from pathlib import Path
import sys
import unittest

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
PRIOR = Path('/root/fdec032-quantized-python-20261207')
TECHNICAL = {
    'FDEC_TEST_Q5K_1024': (Path('/root/fdec307-q5k-20261206-v2/random-q5k-wide.gguf'),
                          '82375ce4e708eac9cb5e33c70872a0b2a724b3db6b60d8b5df13a071c7b6b9da'),
    'FDEC_TEST_LORA_833_1024': (Path('/root/fdec292-bound-roles-20261206/technical-adapter-833-1024.gguf'),
                               '50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1'),
    'FDEC_TEST_LORA_1234_1024': (Path('/root/fdec292-bound-roles-20261206/technical-adapter-1234-1024.gguf'),
                                '34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57'),
}
TESTS = {'test_quantized.py': '0c99dcd1260a193f35564ebfbfbc79b68fc1da97eb2213371690317fdc5f7f82',
         'test_candidate.py': 'af205777b8202958d7927cc1a068d4f6cbe8c91282ce2c4e847216329a6e6bf9'}


def sha(path, normalize=False):
    data = path.read_bytes()
    return hashlib.sha256(data.replace(b'\r\n', b'\n') if normalize else data).hexdigest()


def main():
    if os.geteuid() != 0 or sys.version_info[:2] != (3, 13) or sys.flags.isolated != 1:
        raise RuntimeError('invalid technical preflight interpreter')
    sys.path.insert(0, str(ROOT))
    import verify_prior_v3
    verify_prior_v3.UNIT = 'fdec315-technical-v1'
    verify_prior_v3.check_isolation()
    environment = PRIOR / 'wheel-test-env-technical-v1'
    if Path(sys.prefix).resolve() != environment:
        raise RuntimeError('unexpected technical environment')
    import fdemailclassifier as fdec
    from fdemailclassifier import _native
    if (not Path(fdec.__file__).resolve().is_relative_to(environment)
            or not Path(_native.__file__).resolve().is_relative_to(environment)):
        raise RuntimeError('unexpected technical wheel')
    for key, (path, expected) in TECHNICAL.items():
        if os.environ.get(key) != str(path) or sha(path) != expected:
            raise RuntimeError('technical fixture differs')
    tests = PRIOR / 'source-v1/bindings/python/tests'
    for name, expected in TESTS.items():
        if sha(tests / name, normalize=True) != expected:
            raise RuntimeError('technical test differs')
    sys.path.insert(0, str(tests))
    import test_quantized
    import selected_fixture
    original = test_quantized.signed_synthetic_shared

    def use_new_signer(root, technical=None):
        manifest, description, _, _, lineage = original(root, technical)
        first, second = selected_fixture.test_observations(manifest, lineage, description, str(root))
        return manifest, description, first, second, lineage

    test_quantized.signed_synthetic_shared = use_new_signer
    suite = unittest.defaultTestLoader.loadTestsFromName(
        'test_quantized.NativeInputTests.test_technical_security_profile_starts_and_classifies')
    fd = os.open(ROOT / 'technical-preflight-v1.log', os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    if result.testsRun != 1 or result.skipped or not result.wasSuccessful():
        raise RuntimeError('technical Python preflight failed')


if __name__ == '__main__':
    main()
