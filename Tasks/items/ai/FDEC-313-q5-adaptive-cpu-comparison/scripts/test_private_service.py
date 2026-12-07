#!/usr/bin/env python3
"""Synthetic checks that no private work precedes the live-unit gate."""
import json
import unittest
from unittest import mock
import private_service


class ServiceTests(unittest.TestCase):
    def test_denied_or_missing_gate_never_enters_private_prepare(self):
        for error in (TimeoutError(), PermissionError(), ValueError()):
            with self.subTest(error=type(error).__name__), \
                 mock.patch.object(private_service.private_prepare, 'private_directory'), \
                 mock.patch.object(private_service.private_prepare, 'check_isolation'), \
                 mock.patch.object(private_service.stage_gate, 'wait', side_effect=error), \
                 mock.patch.object(private_service.private_prepare, 'main') as private:
                with self.assertRaises(type(error)):
                    private_service.perform('private', 'a' * 64, 'b' * 64)
                private.assert_not_called()

    def test_synthetic_mode_writes_only_probe_after_gate(self):
        with mock.patch.object(private_service.private_prepare, 'private_directory'), \
             mock.patch.object(private_service.private_prepare, 'check_isolation') as isolation, \
             mock.patch.object(private_service.stage_gate, 'wait', return_value='c' * 32), \
             mock.patch.object(private_service.private_prepare, 'save') as save, \
             mock.patch.object(private_service.private_prepare, 'main') as private, \
             mock.patch.object(private_service.os, 'getpid', return_value=42):
            private_service.perform('synthetic', 'a' * 64, 'b' * 64)
        isolation.assert_called_once_with('fdec313-launcher-preflight-v1')
        private.assert_not_called()
        result = json.loads(save.call_args.args[1])
        self.assertEqual((result['phase'], result['pid'], result['invocation']), ('complete', 42, 'c' * 32))

    def test_private_receipt_requires_success_and_binds_preparation(self):
        with mock.patch.object(private_service.private_prepare, 'private_directory'), \
             mock.patch.object(private_service.private_prepare, 'check_isolation'), \
             mock.patch.object(private_service.stage_gate, 'wait', return_value='c' * 32), \
             mock.patch.object(private_service.private_prepare, 'main') as private, \
             mock.patch.object(private_service.protected_inputs, 'read_private', return_value=b'private-proof'), \
             mock.patch.object(private_service.protected_inputs, 'verify', return_value={'source': 'invented'}), \
             mock.patch.object(private_service.private_records, 'verify_preparation', return_value='d' * 64), \
             mock.patch.object(private_service.private_prepare, 'save') as save, \
             mock.patch.object(private_service.private_prepare, 'sync_directory') as sync, \
             mock.patch.object(private_service.os, 'getpid', return_value=42):
            private_service.perform('private', 'a' * 64, 'b' * 64)
        private.assert_called_once()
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
             mock.patch.object(private_service.private_records, 'verify_preparation', return_value='d' * 64), \
             mock.patch.object(private_service.private_prepare, 'save') as save:
            with self.assertRaises(RuntimeError):
                private_service.perform('private', 'a' * 64, 'b' * 64)
        save.assert_not_called()


if __name__ == '__main__':
    unittest.main()
