#!/usr/bin/env python3
"""Exercise the Linux memfd compatibility path with invented bytes."""
import errno
import fcntl
import hashlib
import importlib.util
import os
import resource
import tempfile
import unittest
from pathlib import Path

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
spec = importlib.util.spec_from_file_location('run_case', Path(__file__).with_name('run_case.py'))
case = importlib.util.module_from_spec(spec)
spec.loader.exec_module(case)


class SealTests(unittest.TestCase):
    def test_sealed_bytes_reject_write_and_resize(self):
        fd = case.seal_bytes(b'artificial', 'fdec283-test')
        try:
            self.assertEqual(os.read(fd, 10), b'artificial')
            self.assertTrue(fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
            for operation in (lambda: os.write(fd, b'x'), lambda: os.ftruncate(fd, 1), lambda: os.ftruncate(fd, 100)):
                with self.assertRaises(OSError) as caught:
                    operation()
                self.assertEqual(caught.exception.errno, errno.EPERM)
        finally:
            os.close(fd)

    def test_model_digest_and_size_fail_closed(self):
        with tempfile.TemporaryDirectory(prefix='fdec283-seal-test-') as name:
            path = Path(name)/'model'; path.write_bytes(b'fake')
            digest = hashlib.sha256(b'fake').hexdigest()
            fd = case.seal_model(path, digest, 4)
            os.close(fd)
            with self.assertRaises(RuntimeError):
                case.seal_model(path, '0'*64, 4)
            with self.assertRaises(RuntimeError):
                case.seal_model(path, digest, 5)


if __name__ == '__main__':
    unittest.main()
