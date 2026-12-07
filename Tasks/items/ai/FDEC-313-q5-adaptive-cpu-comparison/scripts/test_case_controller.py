#!/usr/bin/env python3
"""Synthetic controls for the case launch bootstrap inventory."""
import ast
import sys
import types
import unittest

try:
    import fcntl  # noqa: F401
except ImportError:
    sys.modules['fcntl'] = types.ModuleType('fcntl')
import case_controller


class CaseControllerTests(unittest.TestCase):
    def test_bootstrap_exact_inventory_and_service(self):
        for mode in ('synthetic', 'deny', 'small', 'large', 'adaptive', 'long'):
            case_controller.configure(mode)
            source = case_controller.base.BOOTSTRAP
            names = next(node for node in ast.parse(source).body
                         if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'names'
                                                                 for target in node.targets))
            self.assertEqual(ast.literal_eval(names.value), case_controller.FILES)
            self.assertIn('import case_service', source)
            self.assertNotIn('import private_service', source)
            compile(source, '<bootstrap>', 'exec')


if __name__ == '__main__':
    unittest.main()
