"""Synthetic security checks for the original-workstation return boundary."""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_handoff as fixtures
import cpu_return_receiver as receiver
import mlx_handoff as handoff
from trainer_config import TrainerError


class FullReceiverTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.Fixtures(methodName='runTest')
        self.fixture.setUp()
        initial = self.fixture.prepare()
        self.bundle = self.fixture.bundle(initial)
        # A counterfactual authority entirely inside this isolated fixture.  It
        # cannot confirm an owner or authorize actual data outside the test.
        hp = self.fixture.store / 'handoff'
        manifest = handoff.read(hp / 'manifest.json')
        manifest['purpose'] = 'actual-training'
        manifest['origin'] = {'platform': 'darwin', 'architecture': 'arm64'}
        (hp / 'manifest.json').write_text(handoff.canonical(manifest), encoding='utf-8')
        receipt = {'schema': 'fdec-mlx-handoff-receipt/v1', 'manifest_sha256': handoff.digest(manifest),
                   'hmac_sha256': handoff.signature(manifest, initial.key, b'fdec-mlx-handoff/v1\0')}
        (hp / 'receipt.json').write_text(handoff.canonical(receipt), encoding='utf-8')
        self.authorization = handoff.Handoff(hp, root=self.fixture.repo)
        approval = {'schema': 'fdec-owner-transition/v1', 'source_sha': manifest['source']['source_sha'],
                    'handoff_sha256': self.authorization.sha256, 'scope': 'actual-training',
                    'confirmation': 'explicit-project-owner-device-transition',
                    'confirmed_at': datetime.now(timezone.utc).isoformat()}
        self.fixture.owner.write_text(handoff.canonical(approval), encoding='utf-8')
        self.authorization.authorize('actual-training')
        result = handoff.read(self.bundle / 'manifest.json')
        result.update(handoff_sha256=self.authorization.sha256, purpose='actual-training',
                      owner_confirmation_sha256=self.authorization.approval_sha256,
                      report={'schema': 'fdec-mlx-trained-return/v1', 'simulation': False,
                              'actual_apple_execution': True, 'actual_email_training': True,
                              'checkpoint_complete': True})
        for name in ('evaluation/report.json', 'evaluation/probe.safetensors', 'evaluation/receipt.json'):
            path = self.bundle / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b'synthetic-test-only')
            result['files'].append(dict(path=name, **handoff.file_identity(path)))
        (self.bundle / 'manifest.json').write_text(handoff.canonical(result), encoding='utf-8')
        receipt = {'schema': 'fdec-mlx-return-receipt/v1', 'manifest_sha256': handoff.digest(result),
                   'hmac_sha256': handoff.signature(result, self.authorization.key, b'fdec-mlx-return/v1\0')}
        (self.bundle / 'receipt.json').write_text(handoff.canonical(receipt), encoding='utf-8')
        self.owner = self.fixture.store / 'receiver-owner.json'
        self.owner_data = {'schema': 'fdec-owner-return/v1', 'source_sha': manifest['source']['source_sha'],
                           'handoff_sha256': self.authorization.sha256, 'return_sha256': handoff.digest(result),
                           'host_sha256': 'a' * 64, 'target': 'windows-wsl2-x86_64-cpu',
                           'confirmation': 'explicit-project-owner-original-workstation-return',
                           'recorded_at': datetime.now(timezone.utc).isoformat()}
        self.write_owner()
        self.real_host_identity = receiver.host_identity
        self.host = patch.object(receiver, 'host_identity', return_value='a' * 64)
        self.host.start()

    def tearDown(self):
        self.host.stop()
        self.fixture.tearDown()

    def write_owner(self):
        self.owner.write_text(handoff.canonical(self.owner_data), encoding='utf-8')

    def admit(self):
        return receiver.AuthorizedReceiver(self.authorization, self.bundle, self.owner)

    def test_owner_bound_return_rechecks_artifacts_and_confirmation(self):
        permit = self.admit()
        permit.check(self.authorization, self.bundle, full=True)
        path = self.bundle / 'adapter/adapter_model.safetensors'
        original = path.read_bytes()
        path.write_bytes(original + b'altered')
        with self.assertRaisesRegex(TrainerError, 'return_artifact_changed'):
            permit.check(self.authorization, self.bundle)
        path.write_bytes(original)
        self.owner_data['recorded_at'] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        self.write_owner()
        with self.assertRaisesRegex(TrainerError, 'receiver_owner_confirmation_changed'):
            permit.check(self.authorization, self.bundle)

    def test_missing_wrong_host_wrong_return_and_future_owner_are_rejected(self):
        self.owner.unlink()
        with self.assertRaisesRegex(TrainerError, 'receiver_owner_confirmation_unavailable'):
            self.admit()
        for field, value, diagnostic in (
            ('host_sha256', 'b' * 64, 'receiver_owner_confirmation_not_bound'),
            ('return_sha256', '0' * 64, 'receiver_owner_confirmation_not_bound'),
            ('recorded_at', (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
             'receiver_owner_confirmation_time_invalid'),
        ):
            original = self.owner_data[field]
            self.owner_data[field] = value
            self.write_owner()
            with self.assertRaisesRegex(TrainerError, diagnostic):
                self.admit()
            self.owner_data[field] = original

    def test_changed_return_receipt_and_source_are_rejected(self):
        receipt = self.bundle / 'receipt.json'
        original = receipt.read_bytes()
        value = json.loads(original)
        value['hmac_sha256'] = '0' * 64
        receipt.write_text(json.dumps(value), encoding='utf-8')
        with self.assertRaisesRegex(TrainerError, 'return_receipt_rejected'):
            self.admit()
        receipt.write_bytes(original)
        (self.fixture.repo / 'source.py').write_text('changed = True\n', encoding='utf-8')
        with self.assertRaisesRegex(TrainerError, 'handoff_working_source_drift'):
            self.admit()

    def test_adapter_snapshot_is_immutable_and_owned(self):
        permit = self.admit()
        source = self.bundle / 'adapter/adapter_model.safetensors'
        original = source.read_bytes()
        with permit.frozen_adapter(self.authorization, self.bundle) as staged:
            self.assertEqual((staged / source.name).read_bytes(), original)
            source.write_bytes(original + b'altered')
            self.assertEqual((staged / source.name).read_bytes(), original)
            with self.assertRaisesRegex(TrainerError, 'return_artifact_changed'):
                permit.check(self.authorization, self.bundle)
            source.write_bytes(original)
            saved_stage = staged.parent
        self.assertFalse(saved_stage.exists())

    def test_runtime_requires_explicit_pinned_cpu_distribution(self):
        permit = object.__new__(receiver.AuthorizedReceiver)
        versions = {'torch': '2.15.0+cpu', 'transformers': '5.23.0', 'peft': '0.22.0',
                    'numpy': '2.5.5', 'safetensors': '0.8.0'}
        with patch.object(receiver.sys, 'version_info', (3, 14, 0)), \
             patch.object(receiver.unicodedata, 'unidata_version', '16.0.0'), \
             patch.object(receiver.importlib.metadata, 'version', side_effect=versions.__getitem__):
            permit.require_runtime()
            versions['torch'] = '2.15.0'
            with self.assertRaisesRegex(TrainerError, 'receiver_cpu_runtime_unverified'):
                permit.require_runtime()

    def test_actual_verifier_rejects_an_unqualified_receiver(self):
        import mlx_return_training
        args = SimpleNamespace(export_dir='unused', model_dir='unused', llama_cpp_dir='unused')
        with self.assertRaisesRegex(TrainerError, 'receiver_authority_invalid'):
            mlx_return_training.verify_actual(self.bundle, authorization=self.authorization,
                                              args=args, receiver=object())

    def test_cli_rejects_nonisolated_execution_before_importing_producer(self):
        import receive_actual_wsl
        with patch.object(receive_actual_wsl.sys, 'flags', SimpleNamespace(isolated=0)):
            with self.assertRaisesRegex(RuntimeError, 'receiver_isolated_python_required'):
                receive_actual_wsl.run(SimpleNamespace(opt_in=True))
        with patch.object(receive_actual_wsl.sys, 'flags', SimpleNamespace(isolated=1)):
            with self.assertRaisesRegex(RuntimeError, 'explicit_opt_in_required'):
                receive_actual_wsl.run(SimpleNamespace(opt_in=False))

    def test_import_transition_loads_the_producer_tree(self):
        producer = self.fixture.repo / 'training/finetune'
        producer.mkdir(parents=True, exist_ok=True)
        (producer / 'fdec_import_fixture.py').write_text('ORIGIN = "producer"\n', encoding='utf-8')
        for area in ('baseline', 'eval'):
            directory = self.fixture.repo / 'training' / area
            directory.mkdir(parents=True, exist_ok=True)
            (directory / ('fdec_' + area + '_fixture.py')).write_text('ORIGIN = "producer"\n', encoding='utf-8')
        current = fixtures.ROOT / 'training/finetune'
        script = ('import sys; sys.path.insert(0, %r); import receive_actual_wsl, cpu_return_receiver; '
                  'receive_actual_wsl.replace_project_imports(__import__("pathlib").Path(%r)); '
                  'assert "cpu_return_receiver" not in sys.modules; import fdec_import_fixture; '
                  'assert fdec_import_fixture.ORIGIN == "producer"; '
                  'import fdec_baseline_fixture, fdec_eval_fixture; '
                  'assert fdec_baseline_fixture.ORIGIN == fdec_eval_fixture.ORIGIN == "producer"'
                  % (str(current), str(self.fixture.repo)))
        result = subprocess.run([sys.executable, '-I', '-c', script], capture_output=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))

    def test_isolated_cli_never_imports_changed_producer(self):
        producer_file = self.fixture.repo / 'training/finetune/mlx_handoff.py'
        producer_file.parent.mkdir(parents=True, exist_ok=True)
        marker = self.fixture.base / 'untrusted-import-ran'
        producer_file.write_text('from pathlib import Path\nPath(%r).write_text("bad")\n' % str(marker), encoding='utf-8')
        cli = fixtures.ROOT / 'training/finetune/receive_actual_wsl.py'
        command = [sys.executable, '-I', str(cli), '--opt-in', '--producer-root', str(self.fixture.repo),
                   '--handoff-dir', str(self.fixture.store / 'handoff'), '--received-dir', str(self.bundle),
                   '--receiver-owner-file', str(self.owner)]
        for name in ('export-dir', 'llama-cpp-dir', 'config', 'inventory', 'consent', 'split-dir',
                     'training-annotations', 'training-prompt', 'annotations', 'model-dir', 'source-run'):
            command.extend(['--' + name, str(self.fixture.base / 'unused')])
        result = subprocess.run(command, capture_output=True, timeout=120, env=os.environ.copy())
        self.assertEqual(result.returncode, 2)
        self.assertFalse(marker.exists())

    def test_host_binding_rejects_non_wsl_and_wrong_architecture(self):
        with patch.object(receiver.sys, 'platform', 'linux'), \
             patch.object(receiver.platform, 'machine', return_value='x86_64'), \
             patch.object(receiver.platform, 'release', return_value='plain-linux'):
            with self.assertRaisesRegex(TrainerError, 'receiver_requires_owner_selected_wsl2'):
                self.real_host_identity()
        with patch.object(receiver.sys, 'platform', 'linux'), \
             patch.object(receiver.platform, 'machine', return_value='arm64'), \
             patch.object(receiver.platform, 'release', return_value='microsoft-wsl2'):
            with self.assertRaisesRegex(TrainerError, 'receiver_requires_owner_selected_wsl2'):
                self.real_host_identity()

    @unittest.skipUnless(os.name == 'posix', 'process-group boundary requires POSIX')
    def test_timeout_stops_owned_process_group(self):
        ready = self.fixture.base / 'child-started'
        late = self.fixture.base / 'child-survived'
        child = 'import time; from pathlib import Path; time.sleep(3); Path(%r).write_text("bad")' % str(late)
        parent = ('import subprocess,sys,time; from pathlib import Path; '
                  'subprocess.Popen([sys.executable,"-c",%r]); Path(%r).write_text("ready"); time.sleep(30)'
                  % (child, str(ready)))
        with self.assertRaises(subprocess.TimeoutExpired):
            receiver._run([sys.executable, '-c', parent], timeout=1.5, environment=os.environ.copy())
        self.assertTrue(ready.exists())
        time.sleep(3)
        self.assertFalse(late.exists())

    def test_bounded_gguf_probe_rejects_mismatched_results(self):
        class ExportError(ValueError):
            pass

        common = SimpleNamespace(ExportError=ExportError,
                                 digest_file=lambda *args: {'sha256': 'expected-executable'})
        permit = object.__new__(receiver.AuthorizedReceiver)
        build = {'executable_sha256': 'expected-executable'}
        calls = []

        def fake_run(command, *, timeout, environment):
            calls.append(command)
            self.assertEqual(environment['HF_HUB_OFFLINE'], '1')
            self.assertIn('--ctx-size', command)
            self.assertEqual(command[command.index('--ctx-size') + 1], '128')
            return SimpleNamespace(returncode=0, stdout=b'a' if len(calls) == 1 else b'b')

        with patch.dict(sys.modules, {'common': common}), patch.object(receiver, '_run', side_effect=fake_run):
            with self.assertRaisesRegex(ExportError, 'merged_and_adapter_runtime_probe_differ'):
                permit.compare(self.fixture.base, self.fixture.base / 'engine', build, lambda: None)
        self.assertEqual(len(calls), 2)


if __name__ == '__main__':
    unittest.main()
