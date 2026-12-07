#!/usr/bin/env python3
"""Synthetic paired build receipt and artifact declaration checks."""
import copy
import hashlib
import json
import unittest
import build_records


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


class BuildRecordTests(unittest.TestCase):
    def setUp(self):
        self.pid, self.nonce, self.manifest, self.invocation = 42, 'a' * 64, 'b' * 64, 'c' * 32
        registry = {'crate_count': 74, 'index_files': 87, 'index_sha256': 'd' * 64}
        builds = {}
        for mode in ('default', 'private'):
            target = build_records.ROOT / ('target-' + mode)
            native = target / 'release/build/fdemailclassifier-core-abcdef/out/fdec-native-build'
            builds[mode] = {'binary': str(target / 'release/deps/fdemailclassifier_core-abcdef'),
                            'sha256': 'e' * 64, 'log_sha256': 'f' * 64,
                            'native': {'cache': str(native / 'CMakeCache.txt'), 'cache_sha256': '1' * 64,
                                       'flags': str(native / 'CMakeFiles/fdec_native.dir/flags.make'), 'flags_sha256': '2' * 64},
                            'registry': dict(registry),
                            'metrics': {'outcome': 'success', 'returncode': 0, 'elapsed_seconds': 1.0,
                                        'child_peak_rss_bytes': 100, 'child_user_seconds': 0.5, 'child_system_seconds': 0.1}}
        self.build = {'schema': 'fdec313-private-build/v1', 'phase': 'complete', 'inputs': {'invented': True},
                      'builds': builds, 'features': build_records.FEATURES, 'llama_revision': build_records.LLAMA_REVISION,
                      'system_tools': {name: {'path': '/usr/bin/' + name, 'sha256': '3' * 64}
                                       for name in ('cc', 'c++', 'cmake', 'gmake', 'ar', 'ld', 'git')},
                      'resources': {'memory_events': {'oom': 0, 'oom_kill': 0, 'max': 0}, 'cgroup_peak_bytes': 100}}

    def verify(self, value=None, receipt_override=None):
        data = encoded(self.build if value is None else value)
        receipt = {'schema': 'fdec313-private-build-completion/v1', 'phase': 'complete', 'unit': build_records.UNIT,
                   'pid': self.pid, 'nonce': self.nonce, 'manifest': self.manifest, 'invocation': self.invocation,
                   'build_sha256': hashlib.sha256(data).hexdigest()}
        if receipt_override:
            receipt.update(receipt_override)
        return build_records.verify(encoded(receipt), data, self.pid, self.nonce, self.manifest,
                                    self.invocation, self.build['inputs'])

    def test_valid_receipt_returns_exact_artifact_inventory(self):
        self.assertEqual(len(self.verify()['artifacts']), 8)

    def test_rejects_bad_identity_status_registry_and_path(self):
        with self.assertRaises(ValueError):
            self.verify(receipt_override={'nonce': 'd' * 64})
        cases = []
        value = copy.deepcopy(self.build); value['builds']['private']['registry']['index_sha256'] = '8' * 64; cases.append(value)
        value = copy.deepcopy(self.build); value['builds']['default']['metrics']['outcome'] = 'timeout'; cases.append(value)
        value = copy.deepcopy(self.build); value['resources']['memory_events']['oom_kill'] = 1; cases.append(value)
        value = copy.deepcopy(self.build); value['builds']['private']['binary'] = '/tmp/other'; cases.append(value)
        value = copy.deepcopy(self.build); value['builds']['private']['native']['cache'] += '/../CMakeCache.txt'; cases.append(value)
        value = copy.deepcopy(self.build); value['inputs'] = {'unrelated': True}; cases.append(value)
        value = copy.deepcopy(self.build); value['builds']['default']['metrics']['child_peak_rss_bytes'] = 0; cases.append(value)
        for value in cases:
            with self.assertRaises(ValueError):
                self.verify(value)


if __name__ == '__main__':
    unittest.main()
