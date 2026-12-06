#!/usr/bin/env python3
"""Synthetic checks for nonfinal partial snapshots; no model inputs are read."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0,'/root/fdec287-shared-quantized-20261206')
import partial_status as partial


class FakeController:
    MODES = ('tech-f16-v2','tech-q8-v2','tech-q4-v2','f16','q8','q4')
    def __init__(self): self.running = False
    def checked(self,path,private=False): return None
    def sha(self,path): return hashlib.sha256(path.read_bytes()).hexdigest()
    def show(self,unit):
        return {'ActiveState':'active','SubState':'running' if self.running else 'exited'}
    def terminal(self,unit,status): return status['SubState'] == 'exited'
    def save(self,path,data): path.write_text(json.dumps(data),encoding='ascii')


class PartialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='fdec287-partial-')
        self.root = Path(self.tmp.name)
        self.control = FakeController()
        self.matrix = {'phase':'running','controller_sha256':partial.CONTROLLER_SHA,
                       'cases':[{'mode':'tech-f16-v2','unit':'fdec287-case-v1-tech-f16-v2','phase':'complete'}]}
        (self.root/'matrix-v1.json').write_text(json.dumps(self.matrix),encoding='ascii')
        self.root_patch = mock.patch.object(partial,'ROOT',self.root); self.root_patch.start()
        self.load_patch = mock.patch.object(partial,'load_controller',return_value=self.control); self.load_patch.start()
        self.argv_patch = mock.patch.object(sys,'argv',['partial_status.py']); self.argv_patch.start()

    def tearDown(self):
        self.argv_patch.stop(); self.load_patch.stop(); self.root_patch.stop(); self.tmp.cleanup()

    def test_snapshot_never_claims_controller_terminated(self):
        partial.main()
        value = json.loads((self.root/'partial-summary-v1.json').read_bytes())
        self.assertEqual(value['phase'],'nonfinal_snapshot')
        self.assertEqual(value['controller_outcome'],'unknown_must_be_reconciled_externally')
        self.assertNotIn('unstarted',value)
        self.assertEqual(value['not_listed_at_snapshot'],list(self.control.MODES[1:]))
        self.assertEqual(value['matrix_sha256'],self.control.sha(self.root/'matrix-v1.json'))

    def test_running_case_is_rejected(self):
        self.control.running = True
        with self.assertRaises(RuntimeError): partial.main()
        self.assertFalse((self.root/'partial-summary-v1.json').exists())

    def test_changed_matrix_is_rejected(self):
        original = self.control.sha
        def changed(path):
            path.write_text('{"changed":true}',encoding='ascii')
            return original(path)
        self.control.sha = changed
        with self.assertRaises(RuntimeError): partial.main()
        self.assertFalse((self.root/'partial-summary-v1.json').exists())


if __name__ == '__main__':
    unittest.main()
