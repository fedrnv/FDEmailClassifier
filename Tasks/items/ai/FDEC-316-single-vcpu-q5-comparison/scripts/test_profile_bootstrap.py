import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import profile_bootstrap


@unittest.skipUnless(hasattr(os, 'O_NOFOLLOW') and hasattr(os, 'geteuid') and os.geteuid() == 0,
                     'requires root POSIX no-follow support')
class ProfileBootstrapTests(unittest.TestCase):
    def test_only_empty_per_case_bytecode_prefix_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            folder = root / 'case-selftestgate-v1' / 'empty-pycache'
            folder.mkdir(mode=0o700, parents=True)
            with mock.patch.object(profile_bootstrap, 'ROOT', root), \
                 mock.patch.object(sys, 'pycache_prefix', str(folder)), \
                 mock.patch.object(sys, 'dont_write_bytecode', True):
                profile_bootstrap.check_empty_pycache('selftestgate')
                (folder / 'stale.pyc').write_bytes(b'stale')
                with self.assertRaises(RuntimeError):
                    profile_bootstrap.check_empty_pycache('selftestgate')
                (folder / 'stale.pyc').unlink()
                with mock.patch.object(sys, 'pycache_prefix', None), self.assertRaises(RuntimeError):
                    profile_bootstrap.check_empty_pycache('selftestgate')
                with mock.patch.object(sys, 'dont_write_bytecode', False), self.assertRaises(RuntimeError):
                    profile_bootstrap.check_empty_pycache('selftestgate')

    def test_exact_code_inventory_and_content(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            file = root / 'probe.py'
            file.write_bytes(b'example\n')
            expected = hashlib.sha256(b'example\n').hexdigest()
            with mock.patch.object(profile_bootstrap, 'CODE', root), \
                 mock.patch.dict(profile_bootstrap.FILES, {'probe.py': expected}, clear=True):
                self.assertEqual(profile_bootstrap.check_code()['probe.py'], b'example\n')
                file.write_bytes(b'altered\n')
                with self.assertRaises(RuntimeError):
                    profile_bootstrap.check_code()
                file.write_bytes(b'example\n')
                (root / 'extra').write_bytes(b'extra')
                with self.assertRaises(RuntimeError):
                    profile_bootstrap.check_code()

    def test_gate_requires_exact_nonce_pid_and_invocation(self):
        for altered in (False, True):
            with self.subTest(altered=altered), tempfile.TemporaryDirectory() as temp:
                root = Path(temp).resolve()
                folder = root / 'case-selftestgate-v1'
                folder.mkdir(mode=0o700)
                intent = {'schema': 'fdec316-case-intent/v1', 'case': 'selftestgate', 'nonce': 'a' * 64}
                (folder / 'intent.json').write_text(json.dumps(intent), encoding='ascii')
                (folder / 'intent.json').chmod(0o600)
                binding = {'wheel': 'synthetic'}
                ready = {'schema': 'fdec316-case-gate/v1', 'case': 'selftestgate', 'nonce': 'a' * 64,
                         'pid': os.getpid(), 'invocation': 'b' * 32, 'binding': binding}
                if altered:
                    ready['nonce'] = 'c' * 64
                (folder / 'gate.json').write_text(json.dumps(ready, sort_keys=True, separators=(',', ':')),
                                                  encoding='ascii')
                (folder / 'gate.json').chmod(0o600)
                with mock.patch.object(profile_bootstrap, 'ROOT', root), \
                     mock.patch.dict(os.environ, {'INVOCATION_ID': 'b' * 32}):
                    if altered:
                        with self.assertRaises(RuntimeError):
                            profile_bootstrap.gate('selftestgate', binding)
                    else:
                        _, observed, _ = profile_bootstrap.gate('selftestgate', binding)
                        self.assertEqual(observed['nonce'], intent['nonce'])

    def test_gate_rejects_late_successful_read(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            folder = root / 'case-selftestgate-v1'
            folder.mkdir(mode=0o700)
            intent = {'schema': 'fdec316-case-intent/v1', 'case': 'selftestgate', 'nonce': 'a' * 64}
            (folder / 'intent.json').write_text(json.dumps(intent), encoding='ascii')
            (folder / 'intent.json').chmod(0o600)
            ready = {'schema': 'fdec316-case-gate/v1', 'case': 'selftestgate', 'nonce': 'a' * 64,
                     'pid': os.getpid(), 'invocation': 'b' * 32, 'binding': {}}
            (folder / 'gate.json').write_text(json.dumps(ready, sort_keys=True, separators=(',', ':')),
                                              encoding='ascii')
            (folder / 'gate.json').chmod(0o600)
            with mock.patch.object(profile_bootstrap, 'ROOT', root), \
                 mock.patch.dict(os.environ, {'INVOCATION_ID': 'b' * 32}), \
                 mock.patch.object(profile_bootstrap.time, 'monotonic', side_effect=[0, 61]):
                with self.assertRaises(RuntimeError):
                    profile_bootstrap.gate('selftestgate', {})


if __name__ == '__main__':
    unittest.main()
