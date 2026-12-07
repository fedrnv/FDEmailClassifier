#!/usr/bin/env python3
import copy
import unittest
import guard_tools as guard


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.base, self.first, self.second = 'a' * 64, 'b' * 64, 'c' * 64
        self.metadata = {'q5_sha256': self.base, 'q5_size': 42}
        self.manifest = {'files': [
            {'path': 'providers/833_step650/adapter-f16.gguf', 'sha256': self.first},
            {'path': 'providers/1234_step960/adapter-f16.gguf', 'sha256': self.second},
        ]}
        self.selected = (guard.HEADER + f'\ngeneral-833 {self.base} {self.first}'
                         + f'\ngeneral-1234 {self.base} {self.second}\nsecurity {self.base} -\n').encode()
        self.technical = (guard.HEADER + f'\ngeneral-833 {guard.TECH_BASE} {guard.TECH_FIRST}'
                          + f'\ngeneral-1234 {guard.TECH_BASE} {guard.TECH_SECOND}'
                          + f'\nsecurity {guard.TECH_BASE} -\n').encode()

    def test_exact_selected_and_technical_tuples(self):
        result = guard.build_guard(self.selected, self.manifest, self.metadata, self.technical)
        self.assertEqual(result, self.selected + b'\n'.join(self.technical.splitlines()[1:]) + b'\n')
        with_extra = self.technical + b'ignored extra tuple\n'
        self.assertEqual(guard.build_guard(self.selected, self.manifest, self.metadata, with_extra), result)

    def test_wrong_extra_or_ambiguous_tuples_are_rejected(self):
        for selected, manifest, metadata, technical in (
            (self.selected + b'other tuple\n', self.manifest, self.metadata, self.technical),
            (self.selected.replace(self.base.encode(), b'd' * 64, 1), self.manifest, self.metadata, self.technical),
            (self.selected, {'files': self.manifest['files'] + [self.manifest['files'][0]]}, self.metadata, self.technical),
            (self.selected, self.manifest, {'q5_sha256': self.base, 'q5_size': 0}, self.technical),
            (self.selected, self.manifest, self.metadata, self.technical.replace(b'security ', b'wrongrole ', 1)),
            (self.selected, self.manifest, self.metadata, self.technical + self.technical.splitlines()[1] + b'\n'),
            (self.selected, {'files': [self.manifest['files'][0], {'path': 'providers/1234_step960/adapter-f16.gguf', 'sha256': self.first}]}, self.metadata, self.technical),
        ):
            with self.assertRaises(ValueError):
                guard.build_guard(selected, copy.deepcopy(manifest), metadata, technical)


if __name__ == '__main__':
    unittest.main()
