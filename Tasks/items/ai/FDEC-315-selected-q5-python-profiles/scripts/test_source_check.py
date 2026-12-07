import hashlib
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
import source_check


@unittest.skipUnless(hasattr(os, 'O_NOFOLLOW'), 'requires POSIX no-follow support')
class SourceCheckTests(unittest.TestCase):
    def test_inventory_and_changed_extra_missing_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            archive, tree = root / 'source.tar', root / 'tree'
            tree.mkdir()
            (tree / 'code').mkdir()
            item = tree / 'code' / 'module.py'
            item.write_bytes(b'print(1)\n')
            with tarfile.open(archive, 'w') as bundle:
                bundle.add(tree / 'code', arcname='code')
            identity = hashlib.sha256(archive.read_bytes()).hexdigest()
            self.assertEqual(source_check.verify(archive, tree, identity), (1, 1))
            item.write_bytes(b'print(2)\n')
            with self.assertRaises(ValueError):
                source_check.verify(archive, tree, identity)
            replacement = hashlib.sha256(b'print(2)\n').hexdigest()
            self.assertEqual(source_check.verify(archive, tree, identity, {'code/module.py': replacement}), (1, 1))
            with self.assertRaises(ValueError):
                source_check.verify(archive, tree, identity, {'unknown': replacement})
            item.write_bytes(b'print(1)\n')
            extra = tree / 'extra'
            extra.write_bytes(b'extra')
            with self.assertRaises(ValueError):
                source_check.verify(archive, tree, identity)
            extra.unlink()
            item.unlink()
            with self.assertRaises(ValueError):
                source_check.verify(archive, tree, identity)

    @unittest.skipUnless(hasattr(os, 'symlink'), 'symlinks unavailable')
    def test_archive_links_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            archive, tree = root / 'source.tar', root / 'tree'
            tree.mkdir()
            with tarfile.open(archive, 'w') as bundle:
                entry = tarfile.TarInfo('bad')
                entry.type, entry.linkname = tarfile.SYMTYPE, 'elsewhere'
                bundle.addfile(entry)
            with self.assertRaises(ValueError):
                source_check.verify(archive, tree, hashlib.sha256(archive.read_bytes()).hexdigest())


if __name__ == '__main__':
    unittest.main()
