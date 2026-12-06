#!/usr/bin/env python3
"""Synthetic unit-state rejection checks, no model access."""
import sys
import unittest
from unittest import mock

sys.path.insert(0, '/root/fdec287-shared-quantized-20261206')
import controller


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.unit = 'fdec287-case-v1-nonexistent-fixture'
        self.good = {'LoadState':'loaded','ActiveState':'active','SubState':'exited',
                     'Result':'success','ExecMainCode':'1','ExecMainStatus':'0','ControlGroup':''}

    def test_only_loaded_successful_exited_unit_is_accepted(self):
        self.assertTrue(controller.terminal(self.unit,self.good))
        for key, value in (('LoadState','not-found'),('ActiveState','inactive'),('SubState','running'),
                           ('Result','failed'),('ExecMainCode','2'),('ExecMainStatus','1'),
                           ('ControlGroup','/system.slice/unrelated.service')):
            state = dict(self.good); state[key] = value
            self.assertFalse(controller.terminal(self.unit,state), key)

    def test_populated_cgroup_is_rejected(self):
        class FakePath:
            def __truediv__(self, value): return self
            def exists(self): return True
            def read_text(self, encoding): return 'populated 1\nfrozen 0\n'
        with mock.patch.object(controller, 'Path', return_value=FakePath()):
            self.assertFalse(controller.terminal(self.unit,self.good))


if __name__ == '__main__':
    unittest.main()
