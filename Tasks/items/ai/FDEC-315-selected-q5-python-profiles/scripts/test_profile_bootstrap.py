import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import profile_bootstrap


@unittest.skipUnless(hasattr(os, 'O_NOFOLLOW') and hasattr(os, 'geteuid') and os.geteuid() == 0,
                     'requires root POSIX no-follow support')
class ProfileBootstrapTests(unittest.TestCase):
    def test_exact_code_inventory_and_content(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            file = root / 'probe.py'
            file.write_bytes(b'example\n')
            expected = hashlib.sha256(b'example\n').hexdigest()
            with mock.patch.object(profile_bootstrap, 'CODE', root), \
                 mock.patch.dict(profile_bootstrap.FILES, {'probe.py': expected}, clear=True):
                self.assertEqual(profile_bootstrap.check_code()['probe.py'], b'example\n')
                file.write_bytes(b'altered\n')
                with self.assertRaises(RuntimeError):
                    profile_bootstrap.check_code()
                file.write_bytes(b'example\n')
                (root / 'extra').write_bytes(b'extra')
                with self.assertRaises(RuntimeError):
                    profile_bootstrap.check_code()


if __name__ == '__main__':
    unittest.main()
