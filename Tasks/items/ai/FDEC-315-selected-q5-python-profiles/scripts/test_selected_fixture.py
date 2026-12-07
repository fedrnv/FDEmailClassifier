import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import selected_fixture


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.files = [
            {'path': 'base/base-f16.gguf', 'sha256': 'a' * 64, 'size': 100},
            {'path': 'providers/833_step650/adapter-f16.gguf', 'sha256': 'b' * 64, 'size': 10},
            {'path': 'providers/1234_step960/adapter-f16.gguf', 'sha256': 'c' * 64, 'size': 11}]
        self.metadata = {'q5_sha256': 'd' * 64, 'q5_size': 50}

    def manifest(self):
        return selected_fixture.canonical({'files': self.files})

    def test_exact_lineage_binds_manifest_and_components(self):
        manifest = self.manifest()
        result = json.loads(selected_fixture.lineage(manifest, self.metadata))
        self.assertEqual(result['original_manifest_sha256'], selected_fixture.digest(manifest))
        self.assertEqual(result['derivative'], {'sha256': 'd' * 64, 'size': 50})
        self.assertEqual(result['adapter_1234']['size'], 11)

    def test_ambiguous_missing_or_invalid_components_are_rejected(self):
        self.files.append(dict(self.files[0]))
        with self.assertRaises(ValueError):
            selected_fixture.lineage(self.manifest(), self.metadata)
        self.files.pop()
        self.files.pop()
        with self.assertRaises(ValueError):
            selected_fixture.lineage(self.manifest(), self.metadata)
        self.files.append({'path': 'providers/1234_step960/adapter-f16.gguf', 'sha256': 'c' * 64, 'size': True})
        with self.assertRaises(ValueError):
            selected_fixture.lineage(self.manifest(), self.metadata)

    @unittest.skipUnless(shutil.which('openssl'), 'requires OpenSSL')
    def test_synthetic_signatures_and_distinct_grants(self):
        with tempfile.TemporaryDirectory() as temp:
            original, derived = selected_fixture.test_observations(b'original', b'derived', b'description', temp)
            self.assertNotEqual(original['grant'], derived['grant'])
            self.assertEqual(original['status'], derived['status'])
            root = Path(temp)
            public = root / 'public.der'
            public.write_bytes(bytes.fromhex('302a300506032b6570032100') + selected_fixture.TEST_PUBLIC)
            for use in (original, derived):
                for domain, body, signature in (
                    (b'fdec-private-use-grant/v2\0', use['grant'], use['grant_signature']),
                    (b'fdec-private-use-status/v1\0', use['status'], use['status_signature']),
                ):
                    message, sig = root / 'message', root / 'signature'
                    message.write_bytes(domain + body)
                    sig.write_bytes(signature)
                    result = subprocess.run(['openssl', 'pkeyutl', '-verify', '-rawin', '-pubin',
                                             '-keyform', 'DER', '-inkey', str(public), '-in', str(message),
                                             '-sigfile', str(sig)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    self.assertEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
