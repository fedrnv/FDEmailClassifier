#!/usr/bin/env python3
"""Synthetic build configuration and failure-retention controls."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import private_build


class PrivateBuildTests(unittest.TestCase):
    def test_build_environments_differ_only_in_target_and_private_guard(self):
        default = private_build.environment(Path('/tmp/default'), 'default')
        private = private_build.environment(Path('/tmp/private'), 'private')
        self.assertNotIn('FDEC_PRIVATE_SHARED_GUARD_FILE', default)
        self.assertEqual(private['FDEC_PRIVATE_SHARED_GUARD_FILE'], str(private_build.private_prepare.DESTINATION / 'guard-list.txt'))
        del private['FDEC_PRIVATE_SHARED_GUARD_FILE']
        default.pop('CARGO_TARGET_DIR')
        private.pop('CARGO_TARGET_DIR')
        default.pop('CARGO_HOME')
        private.pop('CARGO_HOME')
        self.assertEqual(default, private)
        with self.assertRaises(ValueError):
            private_build.environment(Path('/tmp/bad'), 'unrecognized')

    def test_native_config_requires_cpu_small_microbatch_and_f16_cache(self):
        entries = [('FDEC_AVX2', 'ON'), ('FDEC_SHARED_LORA', 'ON'), ('FDEC_SHARED_TEST_COUNTERS', 'ON'),
                   ('FDEC_SMALL_CPU_UBATCH', 'ON'), ('FDEC_CPU_Q8_KV_CACHE', 'OFF'),
                   ('GGML_CUDA', 'OFF'), ('GGML_METAL', 'OFF'), ('GGML_VULKAN', 'OFF')]
        cache = (''.join(f'{name}:BOOL={value}\n' for name, value in entries) + 'FDEC_VULKAN:UNINITIALIZED=OFF\n'
                 + 'CMAKE_C_COMPILER:FILEPATH=/usr/bin/cc\nCMAKE_CXX_COMPILER:FILEPATH=/usr/bin/c++\n'
                 + 'CMAKE_MAKE_PROGRAM:FILEPATH=/usr/bin/gmake\n')
        flags = 'CXX_DEFINES = -DFDEC_SMALL_CPU_UBATCH=1 -DFDEC_SHARED_LORA=1 -DFDEC_SHARED_TEST_COUNTERS=1'
        private_build.validate_configuration(cache, flags)
        for bad_cache, bad_flags in ((cache.replace('GGML_CUDA:BOOL=OFF', 'GGML_CUDA:BOOL=ON'), flags),
                                     (cache.replace('FDEC_CPU_Q8_KV_CACHE:BOOL=OFF', 'FDEC_CPU_Q8_KV_CACHE:BOOL=ON'), flags),
                                     (cache + 'FDEC_SMALL_CPU_UBATCH:BOOL=ON\n', flags),
                                     (cache, flags + ' -DFDEC_CPU_Q8_KV_CACHE=1'), (cache, '')):
            with self.assertRaises(RuntimeError):
                private_build.validate_configuration(bad_cache, bad_flags)

    def test_failed_first_build_is_recorded_and_private_build_not_started(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            work = root / 'private-build-v1'
            metrics = {'outcome': 'failure', 'returncode': 1, 'elapsed_seconds': 1.0,
                       'child_peak_rss_bytes': 1, 'child_user_seconds': 0.1, 'child_system_seconds': 0.1}
            with mock.patch.object(private_build, 'ROOT', root), \
                 mock.patch.object(private_build, 'WORK', work), \
                 mock.patch.object(private_build.private_prepare, 'check_isolation'), \
                 mock.patch.object(private_build.private_prepare, 'private_directory'), \
                 mock.patch.object(private_build.protected_inputs, 'read_private', return_value=b'gate'), \
                 mock.patch.object(private_build.stage_gate, 'validate', return_value='c' * 32), \
                 mock.patch.object(private_build.build_inputs, 'verify', return_value={'invented': True}), \
                 mock.patch.object(private_build, 'check_tools'), \
                 mock.patch.object(private_build, 'read_source', return_value=b'invented lock'), \
                 mock.patch.object(private_build.offline_registry, 'stage', return_value={'invented': True}), \
                 mock.patch.object(private_build, 'check_cargo_configs'), \
                 mock.patch.object(private_build, 'identities', return_value=[b'a' * 64, b'b' * 64, b'c' * 64]), \
                 mock.patch.object(private_build.bounded_child, 'run', return_value=metrics) as child, \
                 mock.patch.object(private_build, 'save') as save:
                with self.assertRaises(RuntimeError):
                    private_build.main('a' * 64, 'b' * 64, 'c' * 32)
            child.assert_called_once()
            self.assertEqual(save.call_args.args[1]['outcome'], 'failure')
            self.assertFalse((work / 'target-private').exists())

    def test_paired_build_orchestration_and_final_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            root, selected = Path(directory).resolve(), [b'a' * 64, b'b' * 64, b'c' * 64]
            work = root / 'private-build-v1'
            metrics = {'outcome': 'success', 'returncode': 0, 'elapsed_seconds': 1.0,
                       'child_peak_rss_bytes': 1, 'child_user_seconds': 0.1, 'child_system_seconds': 0.1}
            def child(_command, env, _cwd, log, _timeout):
                target = Path(env['CARGO_TARGET_DIR'])
                binary = target / 'binary'
                binary.write_bytes(b'public' if target.name == 'target-default' else b' '.join(selected))
                log.write_bytes(b'invented log')
                return dict(metrics)
            def read(path):
                return b'gate' if path.name.endswith('-gate.json') else path.read_bytes()
            with mock.patch.object(private_build, 'ROOT', root), \
                 mock.patch.object(private_build, 'WORK', work), \
                 mock.patch.object(private_build.private_prepare, 'check_isolation'), \
                 mock.patch.object(private_build.private_prepare, 'private_directory'), \
                 mock.patch.object(private_build.private_prepare, 'save', side_effect=lambda path, data: path.write_bytes(data)), \
                 mock.patch.object(private_build.private_prepare, 'sync_directory'), \
                 mock.patch.object(private_build.protected_inputs, 'read_private', side_effect=read), \
                 mock.patch.object(private_build.stage_gate, 'validate', return_value='c' * 32), \
                 mock.patch.object(private_build.build_inputs, 'verify', return_value={'invented': True}) as inputs, \
                 mock.patch.object(private_build, 'check_tools', return_value={'invented': True}), \
                 mock.patch.object(private_build, 'read_source', return_value=b'invented lock'), \
                 mock.patch.object(private_build.offline_registry, 'stage', return_value={'index_sha256': 'x'}), \
                 mock.patch.object(private_build, 'check_cargo_configs'), \
                 mock.patch.object(private_build, 'identities', return_value=selected), \
                 mock.patch.object(private_build.bounded_child, 'run', side_effect=child) as runner, \
                 mock.patch.object(private_build, 'find_binary', side_effect=lambda target: target / 'binary'), \
                 mock.patch.object(private_build, 'configuration', return_value={'invented': True}), \
                 mock.patch.object(private_build, 'sha', side_effect=lambda path: hashlib.sha256(path.read_bytes()).hexdigest()), \
                 mock.patch.object(private_build, 'resource_evidence', return_value={'invented': True}):
                result = private_build.main('a' * 64, 'b' * 64, 'c' * 32)
            proof_data = (work / 'build.json').read_bytes()
            proof = json.loads(proof_data)
            self.assertEqual(result, hashlib.sha256(proof_data).hexdigest())
            self.assertEqual(set(proof['builds']), {'default', 'private'})
            self.assertEqual(runner.call_count, 2)
            self.assertEqual(inputs.call_count, 3)


if __name__ == '__main__':
    unittest.main()
