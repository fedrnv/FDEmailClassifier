#!/usr/bin/env python3
"""Synthetic archive, overlay and source-tree integrity controls."""
import hashlib
import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import source_identity


def archive(path, files):
    with tarfile.open(path, 'w') as stream:
        for name, data in files:
            member = tarfile.TarInfo(name)
            member.size = len(data)
            stream.addfile(member, io.BytesIO(data))
    return hashlib.sha256(path.read_bytes()).hexdigest()


class SourceIdentityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        self.base, self.overlay, self.source = root / 'base.tar', root / 'overlay.tar', root / 'source'
        self.source.mkdir()
        (self.source / 'code').mkdir()
        (self.source / 'task').mkdir()
        (self.source / 'code' / 'a').write_bytes(b'transformed')
        (self.source / 'task' / 'b').write_bytes(b'overlay')
        self.base_sha = archive(self.base, [('code/a', b'base'), ('task/b', b'old')])
        self.overlay_sha = archive(self.overlay, [('task/b', b'overlay')])
        self.transformed = {'code/a': hashlib.sha256(b'transformed').hexdigest()}

    def check(self):
        with mock.patch.object(source_identity.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(source_identity.os, 'O_CLOEXEC', 0, create=True):
            return source_identity.verify(self.base, self.overlay, self.source, self.base_sha, self.overlay_sha,
                                          self.transformed, 'task/')

    def test_exact_overlay_and_transform(self):
        self.assertEqual(self.check(), {'file_count': 2, 'directory_count': 2})
        (self.source / 'task' / 'b').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.check()

    def test_extra_missing_or_bad_archive_are_refused(self):
        (self.source / 'extra-dir').mkdir()
        with self.assertRaises(ValueError):
            self.check()
        (self.source / 'extra-dir').rmdir()
        (self.source / 'extra').write_bytes(b'extra')
        with self.assertRaises(ValueError):
            self.check()
        (self.source / 'extra').unlink()
        (self.source / 'code' / 'a').unlink()
        with self.assertRaises(ValueError):
            self.check()
        (self.source / 'code' / 'a').write_bytes(b'transformed')
        self.overlay_sha = 'f' * 64
        with self.assertRaises(ValueError):
            self.check()

    def test_duplicate_and_unsafe_archive_paths_are_refused(self):
        for members in ([('task/b', b'a'), ('task/b', b'b')], [('../escape', b'a')]):
            self.overlay_sha = archive(self.overlay, members)
            with self.assertRaises(ValueError):
                self.check()

    def test_candidate_uses_the_exact_published_contract(self):
        with mock.patch.object(source_identity, 'verify', return_value={'ok': True}) as verify:
            self.assertEqual(source_identity.verify_candidate('base', 'overlay', 'source'), {'ok': True})
        args = verify.call_args.args
        self.assertEqual((args[3], args[4], args[5], args[6]),
                         (source_identity.BASE_SHA, source_identity.OVERLAY_SHA,
                          source_identity.TRANSFORMED, source_identity.OVERLAY_PREFIX))
        self.assertEqual(len(args[5]), 3)

    def test_traversal_errors_and_archive_links_are_refused(self):
        def broken_walk(_source, *, followlinks, onerror):
            onerror(PermissionError('invented traversal failure'))
            return iter(())
        with mock.patch.object(source_identity.os, 'walk', side_effect=broken_walk):
            with self.assertRaises(PermissionError):
                self.check()
        with tarfile.open(self.overlay, 'w') as stream:
            member = tarfile.TarInfo('task/b')
            member.type = tarfile.LNKTYPE
            member.linkname = 'task/elsewhere'
            stream.addfile(member)
        self.overlay_sha = hashlib.sha256(self.overlay.read_bytes()).hexdigest()
        with self.assertRaises(ValueError):
            self.check()


if __name__ == '__main__':
    unittest.main()
