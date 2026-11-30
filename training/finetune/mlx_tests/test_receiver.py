"""Synthetic return-envelope checks; no real data or model acceptance."""

import json
import unittest
from unittest.mock import patch

import test_handoff as fixture
import inspect_return_cli as receiver
import mlx_handoff as handoff
from trainer_config import TrainerError


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture.Fixtures(methodName='runTest')
        self.fixture.setUp()
        self.state = self.fixture.prepare()
        self.bundle = self.fixture.bundle(self.state)

    def tearDown(self):
        self.fixture.tearDown()

    def inspect(self):
        return receiver.inspect_return(producer_root=self.fixture.repo,
                                       handoff_dir=self.fixture.store/'handoff',
                                       received_dir=self.bundle)

    def test_cross_platform_inspection_is_explicitly_partial(self):
        with patch.object(handoff.platform, 'machine', return_value='different-architecture'):
            with self.assertRaisesRegex(TrainerError, 'return_requires_original_environment_class'):
                handoff.verify_return(self.bundle, handoff=self.state)
            result = self.inspect()
        self.assertTrue(result['return_envelope_authenticated'])
        self.assertFalse(result['training_return_complete'])
        self.assertFalse(result['model_runtime_verified'])
        self.assertFalse(result['public_weight_permission'])
        self.assertIsNone(result['return_notice'])

    def test_rejects_modified_artifact_and_unlisted_file(self):
        state = self.bundle/'checkpoint/state.safetensors'
        original = state.read_bytes()
        state.write_bytes(original+b'altered')
        with self.assertRaisesRegex(TrainerError, 'return_artifact_changed'):
            self.inspect()
        state.write_bytes(original)
        (self.bundle/'unlisted').write_text('unexpected')
        with self.assertRaisesRegex(TrainerError, 'return_inventory_changed'):
            self.inspect()

    def test_rejects_modified_return_receipt(self):
        path = self.bundle/'receipt.json'
        receipt = json.loads(path.read_text())
        receipt['hmac_sha256'] = '0'*64
        path.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(TrainerError, 'return_receipt_rejected'):
            self.inspect()

    def test_rejects_changed_owner_confirmation_and_source(self):
        approval = json.loads(self.fixture.owner.read_text())
        approval['handoff_sha256'] = '0'*64
        self.fixture.owner.write_text(json.dumps(approval))
        with self.assertRaisesRegex(TrainerError, 'owner_transition_not_bound'):
            self.inspect()
        self.fixture.approve_fixture(self.state)
        (self.fixture.repo/'source.py').write_text('changed = True\n')
        with self.assertRaisesRegex(TrainerError, 'handoff_working_source_drift'):
            self.inspect()


if __name__ == '__main__':
    unittest.main()
