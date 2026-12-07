import unittest
import guard_check


class GuardCheckTests(unittest.TestCase):
    def setUp(self):
        self.base, self.a, self.b = 'a' * 64, 'b' * 64, 'c' * 64
        self.metadata = {'q5_sha256': self.base, 'q5_size': 100}
        self.manifest = {'files': [
            {'path': 'providers/833_step650/adapter-f16.gguf', 'sha256': self.a},
            {'path': 'providers/1234_step960/adapter-f16.gguf', 'sha256': self.b},
        ]}
        self.guard = (f'fdec-private-shared-guard/v1\ngeneral-833 {self.base} {self.a}\n'
                      f'general-1234 {self.base} {self.b}\nsecurity {self.base} -\n').encode()

    def test_exact_tuples(self):
        guard_check.validate(self.guard, self.manifest, self.metadata)

    def test_wrong_role_duplicate_extra_and_unknown_are_rejected(self):
        wrong = self.guard.replace(b'general-833', b'general-1234')
        extra = self.guard + b'security ' + b'd' * 64 + b' -\n'
        duplicate = self.guard + self.guard.splitlines()[1] + b'\n'
        for value in (wrong, extra, duplicate, self.guard.replace(self.base.encode(), b'd' * 64)):
            with self.subTest(value_length=len(value)), self.assertRaises(ValueError):
                guard_check.validate(value, self.manifest, self.metadata)

    def test_invalid_metadata_and_ambiguous_manifest_are_rejected(self):
        for metadata in ({**self.metadata, 'q5_size': True}, {**self.metadata, 'q5_sha256': '0' * 64}):
            with self.assertRaises(ValueError):
                guard_check.validate(self.guard, self.manifest, metadata)
        self.manifest['files'].append(dict(self.manifest['files'][0]))
        with self.assertRaises(ValueError):
            guard_check.validate(self.guard, self.manifest, self.metadata)


if __name__ == '__main__':
    unittest.main()
