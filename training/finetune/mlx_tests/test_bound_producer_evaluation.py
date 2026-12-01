"""Synthetic checks for the authenticated producer's evaluation contract."""

import sys
import json
import os
from pathlib import Path
import py_compile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'training/finetune'))
import mlx_return_training as current
from trainer_config import TrainerError


class BoundProducerTests(unittest.TestCase):
    def test_exact_source_is_checked_before_and_after_import(self):
        with tempfile.TemporaryDirectory(prefix='fdec-producer-contract-fixture-') as name:
            root = Path(name)
            directory = root / 'training/finetune'
            directory.mkdir(parents=True)
            marker = root / 'imported'
            source = directory / 'mlx_return_training.py'
            source.write_text('from pathlib import Path\nPath(%r).write_text("bad")\n' % str(marker), encoding='utf-8')
            authorization = SimpleNamespace(root=root)
            receiver = SimpleNamespace(check=Mock(side_effect=TrainerError('source_changed')))
            with patch.object(current, 'ROOT', root):
                with self.assertRaisesRegex(TrainerError, 'source_changed'):
                    current.bound_producer_return(authorization, receiver, root)
                self.assertFalse(marker.exists())
                # A forged same-size/same-time bytecode cache must not replace
                # the source that the producer verifier authenticated.
                py_compile.compile(str(source), doraise=True)
                stamp = source.stat()
                source.write_text('from pathlib import Path\nPath(%r).write_text("ok!")\n' % str(marker), encoding='utf-8')
                os.utime(source, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
                receiver.check = Mock()
                current.bound_producer_return(authorization, receiver, root)
                self.assertTrue(marker.exists())
                self.assertEqual(marker.read_text(encoding='utf-8'), 'ok!')
                self.assertEqual(receiver.check.call_count, 2)
            with patch.object(current, 'ROOT', root / 'other'):
                with self.assertRaisesRegex(TrainerError, 'receiver_producer_root_mismatch'):
                    current.bound_producer_return(authorization, receiver, root)

    def test_v2_uses_producer_review_and_bound_prompt_contract(self):
        contract = {'training_prompt_sha256': 'a' * 64, 'system': 'synthetic-only'}
        report = {'schema': 'fdec-mlx-evaluation/v2'}
        producer = SimpleNamespace(evaluation=Mock(return_value=report), check_evaluation=Mock())
        metadata = {'sha256': 'b' * 64, 'size': 1}
        training, gold, context = object(), object(), {'model': 'fixture'}
        prompt = SimpleNamespace(inference_contract=Mock(return_value=contract))
        with patch.object(current, 'bound_producer_return', return_value=producer), \
             patch.object(current.handoff, 'file_identity', return_value=metadata), \
             patch.dict(sys.modules, {'mlx_prompt': prompt}):
            actual, result = current.bound_evaluation(Path('fixture'), object(), object(), training, gold, context)
            self.assertIs(actual, report)
            self.assertEqual(result, contract)
            producer.check_evaluation.assert_called_once_with(report, gold, metadata, context, contract)
            producer.check_evaluation.side_effect = TrainerError('mlx_return_evaluation_not_current')
            with self.assertRaisesRegex(TrainerError, 'mlx_return_evaluation_not_current'):
                current.bound_evaluation(Path('fixture'), object(), object(), training, gold, context)

    def test_v1_uses_producer_review_and_unknown_versions_fail(self):
        report = {'schema': 'fdec-mlx-evaluation/v1'}
        producer = SimpleNamespace(evaluation=Mock(return_value=report), check_evaluation=Mock())
        with patch.object(current, 'bound_producer_return', return_value=producer), \
             patch.object(current.handoff, 'file_identity', return_value={'fixture': True}):
            result, contract = current.bound_evaluation(Path('fixture'), object(), object(), object(), object(), {})
            self.assertIs(result, report)
            self.assertIsNone(contract)
            self.assertEqual(len(producer.check_evaluation.call_args.args), 4)
            producer.evaluation.return_value = {'schema': 'fdec-mlx-evaluation/v3'}
            with self.assertRaisesRegex(TrainerError, 'actual_mlx_evaluation_required'):
                current.bound_evaluation(Path('fixture'), object(), object(), object(), object(), {})

    def test_v2_candidate_preserves_reviewed_inference_contract(self):
        profile = {'model_id': 'fixture/model', 'revision': 'synthetic'}
        contract = {'system': 'synthetic-only', 'training_prompt_sha256': 'a' * 64}
        def write_json(path, value):
            path.write_text(json.dumps(value), encoding='utf-8')
        with tempfile.TemporaryDirectory(prefix='fdec-contract-output-fixture-') as name:
            root = Path(name)
            v1, v2 = root / 'v1', root / 'v2'
            v1.mkdir()
            v2.mkdir()
            current.write_candidate_guidance(v1, profile, None, write_json)
            current.write_candidate_guidance(v2, profile, contract, write_json)
            self.assertFalse((v1 / 'classifier-inference.json').exists())
            self.assertEqual(json.loads((v2 / 'classifier-inference.json').read_text(encoding='utf-8')), contract)
            self.assertIn('classifier-inference.json', (v2 / 'README.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
