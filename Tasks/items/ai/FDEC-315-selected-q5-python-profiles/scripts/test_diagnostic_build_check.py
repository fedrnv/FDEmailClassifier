import hashlib
import os
from pathlib import Path
import tempfile
import unittest
import diagnostic_build_check


@unittest.skipUnless(hasattr(os, 'O_NOFOLLOW') and hasattr(os, 'geteuid') and os.geteuid() == 0,
                     'requires root POSIX no-follow support')
class BuildCheckTests(unittest.TestCase):
    def test_helper_identity_and_exclusive_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            helper = root / 'helper.py'
            data = b'value = 7\n'
            helper.write_bytes(data)
            expected = hashlib.sha256(data).hexdigest()
            self.assertEqual(diagnostic_build_check.load_pinned('fixture', helper, expected).value, 7)
            with self.assertRaises(RuntimeError):
                diagnostic_build_check.load_pinned('fixture', helper, '0' * 64)
            linked = root / 'link.py'
            linked.symlink_to(helper)
            with self.assertRaises(RuntimeError):
                diagnostic_build_check.load_pinned('fixture', linked, expected)
            record = root / 'record'
            diagnostic_build_check.save(record, b'first')
            with self.assertRaises(FileExistsError):
                diagnostic_build_check.save(record, b'second')
            self.assertEqual(record.read_bytes(), b'first')


if __name__ == '__main__':
    unittest.main()
