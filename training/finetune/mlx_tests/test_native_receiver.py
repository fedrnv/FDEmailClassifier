"""Synthetic native-Windows checks; no real data or owner approval."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_full_receiver as full
import cpu_return_receiver
import native_windows_receiver as native
from trainer_config import TrainerError
import windows_job


@unittest.skipUnless(sys.platform == 'win32', 'native Windows receiver')
class NativeReceiverTests(unittest.TestCase):
    def test_owner_bound_fixture_and_private_snapshot(self):
        fixture = full.FullReceiverTests(methodName='runTest')
        fixture.setUp()
        try:
            fixture.owner_data['target'] = 'windows-native-x86_64-cpu'
            fixture.write_owner()
            with patch.object(native, 'host_identity', return_value='a' * 64):
                permit = native.NativeWindowsReceiver(fixture.authorization, fixture.bundle, fixture.owner)
                permit.check(fixture.authorization, fixture.bundle, full=True)
                self.assertEqual(permit.provenance_label(), 'fdec-original-workstation-native-windows-cpu/v1')
                original = fixture.owner_data['target']
                fixture.owner_data['target'] = 'windows-wsl2-x86_64-cpu'
                fixture.write_owner()
                with self.assertRaisesRegex(TrainerError, 'receiver_owner_confirmation_not_bound'):
                    native.NativeWindowsReceiver(fixture.authorization, fixture.bundle, fixture.owner)
                fixture.owner_data['target'] = original
                fixture.write_owner()
                source = fixture.bundle / 'adapter/adapter_model.safetensors'
                raw = source.read_bytes()
                with permit.frozen_adapter(fixture.authorization, fixture.bundle) as staged:
                    self.assertEqual((staged / source.name).read_bytes(), raw)
                    source.write_bytes(raw + b'altered')
                    self.assertEqual((staged / source.name).read_bytes(), raw)
                    with self.assertRaisesRegex(TrainerError, 'return_artifact_changed'):
                        permit.check(fixture.authorization, fixture.bundle)
                    source.write_bytes(raw)
                    stage = staged.parent
                self.assertFalse(stage.exists())
                import mlx_return_training
                args = SimpleNamespace(export_dir='unused', model_dir='unused', llama_cpp_dir='unused')
                with patch.object(mlx_return_training, '_verify_actual', return_value={'fixture': True}) as checked:
                    result = mlx_return_training.verify_actual(fixture.bundle, authorization=fixture.authorization,
                                                               args=args, receiver=permit)
                self.assertEqual(result, {'fixture': True})
                self.assertEqual(checked.call_count, 1)
                class Forged(native.NativeWindowsReceiver):
                    pass
                with self.assertRaisesRegex(TrainerError, 'receiver_authority_invalid'):
                    mlx_return_training.verify_actual(fixture.bundle, authorization=fixture.authorization,
                                                      args=args, receiver=object.__new__(Forged))
        finally:
            fixture.tearDown()

    def test_native_host_runtime_and_wrong_host(self):
        permit = object.__new__(native.NativeWindowsReceiver)
        self.assertEqual(len(native.host_identity()), 64)
        permit.require_runtime()
        with patch.object(native.platform, 'machine', return_value='arm64'):
            with self.assertRaisesRegex(TrainerError, 'receiver_requires_owner_selected_windows'):
                native.host_identity()
        with patch.object(native.importlib.metadata, 'version', return_value='unverified'):
            with self.assertRaisesRegex(TrainerError, 'receiver_cpu_runtime_unverified'):
                permit.require_runtime()

    def test_job_timeout_stops_nested_process(self):
        with tempfile.TemporaryDirectory(prefix='fdec-windows-job-fixture-') as name:
            root = Path(name)
            ready, late = root / 'ready', root / 'late'
            child = 'import time;from pathlib import Path;time.sleep(4);Path(%r).write_text("bad")' % str(late)
            parent = ('import subprocess,sys,time;from pathlib import Path;'
                      'subprocess.Popen([sys.executable,"-c",%r]);Path(%r).write_text("ready");time.sleep(30)'
                      % (child, str(ready)))
            with self.assertRaises(subprocess.TimeoutExpired):
                windows_job.run([sys.executable, '-c', parent], timeout=3, environment=os.environ.copy())
            self.assertTrue(ready.exists())
            time.sleep(5)
            self.assertFalse(late.exists())

    def test_job_returns_exit_code_and_captures_output(self):
        result = windows_job.run([sys.executable, '-c', 'print("synthetic");raise SystemExit(7)'],
                                 timeout=30, environment=os.environ.copy())
        self.assertEqual(result.returncode, 7)
        self.assertEqual(result.stdout.strip(), b'synthetic')

    def test_native_toolchain_builds_a_fresh_cpu_fixture(self):
        root_dir = Path(__file__).resolve().parents[2] / 'export'
        sys.path.insert(0, str(root_dir))
        try:
            with patch.dict(os.environ, {'ProgramFiles(x86)': str(Path(tempfile.gettempdir()) / 'untrusted')}):
                self.assertTrue(native.cmake_executable().is_file())
            with tempfile.TemporaryDirectory(prefix='fdec-native-build-fixture-') as name:
                root = Path(name)
                source = root / 'source'
                source.mkdir()
                (source / 'CMakeLists.txt').write_text(
                    'cmake_minimum_required(VERSION 3.16)\nproject(FDECFixture LANGUAGES CXX)\n'
                    'add_executable(llama-completion main.cpp)\n'
                    'set_target_properties(llama-completion PROPERTIES '
                    'RUNTIME_OUTPUT_DIRECTORY_RELEASE "${CMAKE_BINARY_DIR}/bin/Release")\n', encoding='utf-8')
                (source / 'main.cpp').write_text('int main() { return 0; }\n', encoding='utf-8')
                permit = object.__new__(native.NativeWindowsReceiver)
                executable, record = permit.build(source, root / 'build', 'synthetic-only')
                self.assertEqual(record['source_revision'], 'synthetic-only')
                self.assertEqual(len(record['executable_sha256']), 64)
                result = permit.run_process([str(executable)], timeout=30, environment=os.environ.copy())
                self.assertEqual(result.returncode, 0)
                with self.assertRaisesRegex(ValueError, 'runtime_build_directory_exists'):
                    permit.build(source, root / 'build', 'synthetic-only')
        finally:
            sys.path.remove(str(root_dir))

    def test_isolated_cli_rejects_untrusted_producer_before_import(self):
        cli = Path(__file__).resolve().parents[1] / 'receive_actual_windows.py'
        with tempfile.TemporaryDirectory(prefix='fdec-native-import-fixture-') as name:
            root = Path(name)
            producer = root / 'producer' / 'training' / 'finetune'
            producer.mkdir(parents=True)
            marker = root / 'untrusted-imported'
            (producer / 'mlx_handoff.py').write_text(
                'from pathlib import Path\nPath(%r).write_text("bad")\n' % str(marker), encoding='utf-8')
            arguments = ['--opt-in']
            for option in ('producer-root', 'handoff-dir', 'received-dir', 'receiver-owner-file', 'export-dir',
                           'llama-cpp-dir', 'config', 'inventory', 'consent', 'split-dir', 'training-annotations',
                           'training-prompt', 'annotations', 'model-dir', 'source-run'):
                arguments += ['--' + option, str(root / ('producer' if option == 'producer-root' else 'missing'))]
            for isolated in (False, True):
                result = subprocess.run([sys.executable, *(['-I'] if isolated else []), str(cli), *arguments],
                                        capture_output=True, timeout=60)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(marker.exists())
                if not isolated:
                    self.assertIn(b'receiver_isolated_python_required', result.stderr)


if __name__ == '__main__':
    unittest.main()
