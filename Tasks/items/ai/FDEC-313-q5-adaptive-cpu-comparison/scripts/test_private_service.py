#!/usr/bin/env python3
"""Synthetic checks that no private work precedes the live-unit gate."""
import json
import hashlib
import unittest
from unittest import mock
import private_service


class ServiceTests(unittest.TestCase):
    def test_denied_or_missing_gate_never_enters_private_prepare(self):
        for mode, error in ((mode, error) for mode in ('private', 'build')
                            for error in (TimeoutError(), PermissionError(), ValueError())):
            with self.subTest(mode=mode, error=type(error).__name__), \
                 mock.patch.object(private_service.private_prepare, 'private_directory'), \
                 mock.patch.object(private_service.private_prepare, 'check_isolation'), \
                 mock.patch.object(private_service.stage_gate, 'wait', side_effect=error), \
                 mock.patch.object(private_service.private_prepare, 'main') as private, \
                 mock.patch.object(private_service.private_build, 'main') as build:
                with self.assertRaises(type(error)):
                    private_service.perform(mode, 'a' * 64, 'b' * 64)
                private.assert_not_called()
                build.assert_not_called()

    def test_synthetic_mode_writes_only_probe_after_gate(self):
        with mock.patch.object(private_service.private_prepare, 'private_directory'), \
             mock.patch.object(private_service.private_prepare, 'check_isolation') as isolation, \
             mock.patch.object(private_service.stage_gate, 'wait', return_value='c' * 32), \
             mock.patch.object(private_service.private_prepare, 'save') as save, \
             mock.patch.object(private_service.private_prepare, 'main') as private, \
             mock.patch.object(private_service.os, 'getpid', return_value=42):
            private_service.perform('synthetic', 'a' * 64, 'b' * 64)
        isolation.assert_called_once_with('fdec313-launcher-preflight-v4')
        private.assert_not_called()
        result = json.loads(save.call_args.args[1])
        self.assertEqual((result['phase'], result['pid'], result['invocation']), ('complete', 42, 'c' * 32))

    def test_build_receipt_binds_completed_build(self):
        proof = b'invented build proof'
        digest = hashlib.sha256(proof).hexdigest()
        with mock.patch.object(private_service.private_prepare, 'private_directory'), \
             mock.patch.object(private_service.private_prepare, 'check_isolation'), \
             mock.patch.object(private_service.stage_gate, 'wait', return_value='c' * 32), \
             mock.patch.object(private_service.private_build, 'main', return_value=digest) as build, \
             mock.patch.object(private_service.protected_inputs, 'read_private', return_value=proof), \
             mock.patch.object(private_service.private_prepare, 'save') as save, \
             mock.patch.object(private_service.private_prepare, 'sync_directory') as sync, \
             mock.patch.object(private_service.os, 'getpid', return_value=42):
            private_service.perform('build', 'a' * 64, 'b' * 64)
        build.assert_called_once_with('a' * 64, 'b' * 64, 'c' * 32)
        sync.assert_called_once_with(private_service.private_build.WORK)
        result = json.loads(save.call_args.args[1])
        self.assertEqual((result['unit'], result['build_sha256'], result['pid']),
                         ('fdec313-private-build-v1', digest, 42))

    def test_private_receipt_requires_success_and_binds_preparation(self):
        with mock.patch.object(private_service.private_prepare, 'private_directory'), \
             mock.patch.object(private_service.private_prepare, 'check_isolation'), \
             mock.patch.object(private_service.stage_gate, 'wait', return_value='c' * 32), \
             mock.patch.object(private_service.private_prepare, 'main') as private, \
             mock.patch.object(private_service.protected_inputs, 'read_private', return_value=b'private-proof'), \
             mock.patch.object(private_service.protected_inputs, 'verify', return_value={'source': 'invented'}), \
             mock.patch.object(private_service.private_prepare, 'expected_guard', return_value=b'invented'), \
             mock.patch.object(private_service.private_records, 'verify_preparation', return_value='d' * 64), \
             mock.patch.object(private_service.private_prepare, 'save') as save, \
             mock.patch.object(private_service.private_prepare, 'sync_directory') as sync, \
             mock.patch.object(private_service.os, 'getpid', return_value=42):
            private_service.perform('private', 'a' * 64, 'b' * 64)
        private.assert_called_once_with('a' * 64, 'b' * 64)
        sync.assert_called_once_with(private_service.private_prepare.DESTINATION)
        result = json.loads(save.call_args.args[1])
        self.assertEqual(result['schema'], 'fdec313-private-stage-completion/v1')
        self.assertEqual(result['preparation_sha256'], 'd' * 64)
        self.assertEqual((result['pid'], result['invocation']), (42, 'c' * 32))

        with mock.patch.object(private_service.private_prepare, 'private_directory'), \
             mock.patch.object(private_service.private_prepare, 'check_isolation'), \
             mock.patch.object(private_service.stage_gate, 'wait', return_value='c' * 32), \
             mock.patch.object(private_service.private_prepare, 'main', side_effect=RuntimeError()), \
             mock.patch.object(private_service.private_prepare, 'save') as save:
            with self.assertRaises(RuntimeError):
                private_service.perform('private', 'a' * 64, 'b' * 64)
        save.assert_not_called()

    def test_changed_preparation_never_writes_receipt(self):
        with mock.patch.object(private_service.private_prepare, 'private_directory'), \
             mock.patch.object(private_service.private_prepare, 'check_isolation'), \
             mock.patch.object(private_service.stage_gate, 'wait', return_value='c' * 32), \
             mock.patch.object(private_service.private_prepare, 'main'), \
             mock.patch.object(private_service.protected_inputs, 'read_private',
                               side_effect=[b'proof', b'guard', b'corpus', b'changed']), \
             mock.patch.object(private_service.protected_inputs, 'verify', return_value={}), \
             mock.patch.object(private_service.private_prepare, 'expected_guard', return_value=b'invented'), \
             mock.patch.object(private_service.private_records, 'verify_preparation', return_value='d' * 64), \
             mock.patch.object(private_service.private_prepare, 'save') as save:
            with self.assertRaises(RuntimeError):
                private_service.perform('private', 'a' * 64, 'b' * 64)
        save.assert_not_called()

    def test_receipt_rejects_consistently_substituted_guard(self):
        guard, corpus = b'invented guard', b'invented corpus'
        state = {'q5': {'checked': True}, 'adaptive': {'checked': True},
                 'corpus_sha256': hashlib.sha256(corpus).hexdigest()}
        def run(actual_guard):
            proof = json.dumps({'schema': 'fdec313-private-preparation/v1', 'phase': 'complete',
                                'inputs': state, 'guard_sha256': hashlib.sha256(actual_guard).hexdigest(),
                                'corpus_sha256': state['corpus_sha256']}).encode()
            files = {'preparation.json': proof, 'guard-list.txt': actual_guard, 'corpus.json': corpus}
            with mock.patch.object(private_service.private_prepare, 'private_directory'), \
                 mock.patch.object(private_service.private_prepare, 'check_isolation'), \
                 mock.patch.object(private_service.stage_gate, 'wait', return_value='c' * 32), \
                 mock.patch.object(private_service.private_prepare, 'main'), \
                 mock.patch.object(private_service.protected_inputs, 'read_private', side_effect=lambda path: files[path.name]), \
                 mock.patch.object(private_service.protected_inputs, 'verify', return_value=state), \
                 mock.patch.object(private_service.private_prepare, 'expected_guard', return_value=guard), \
                 mock.patch.object(private_service.private_prepare, 'save') as save, \
                 mock.patch.object(private_service.private_prepare, 'sync_directory'):
                try:
                    private_service.perform('private', 'a' * 64, 'b' * 64)
                    success = True
                except ValueError:
                    success = False
            return success, save.call_count
        self.assertEqual(run(guard), (True, 1))
        self.assertEqual(run(b'substituted guard'), (False, 0))


if __name__ == '__main__':
    unittest.main()
