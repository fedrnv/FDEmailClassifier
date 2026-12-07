#!/usr/bin/env python3
"""Synthetic negative tests for the live isolation-property contract."""
import unittest
import unit_properties


class UnitPropertiesTests(unittest.TestCase):
    def setUp(self):
        self.unit = 'fdec313-private-prepare-v1'
        self.good = dict(unit_properties.EXPECTED, MainPID='1234',
                         ControlGroup='/system.slice/' + self.unit + '.service',
                         InvocationID='a' * 32)

    def test_exact_live_unit(self):
        self.assertEqual(unit_properties.validate(self.good, self.unit), 1234)

    def test_every_missing_or_changed_property_fails(self):
        for key in list(self.good):
            with self.subTest(key=key):
                missing = dict(self.good)
                del missing[key]
                with self.assertRaises(ValueError):
                    unit_properties.validate(missing, self.unit)
                changed = dict(self.good, **{key: 'invalid'})
                with self.assertRaises(ValueError):
                    unit_properties.validate(changed, self.unit)

    def test_duplicate_or_extra_fields_fail(self):
        with self.assertRaises(ValueError):
            unit_properties.parse('MainPID=1\nMainPID=2\n')
        extra = dict(self.good, Extra='unexpected')
        with self.assertRaises(ValueError):
            unit_properties.validate(extra, self.unit)

    def test_build_runtime_must_match_exact_budget(self):
        build = dict(self.good, RuntimeMaxUSec='1h 30min')
        self.assertEqual(unit_properties.validate(build, self.unit, '1h 30min'), 1234)
        with self.assertRaises(ValueError):
            unit_properties.validate(build, self.unit)
        with self.assertRaises(ValueError):
            unit_properties.validate(build, self.unit, 'unbounded')


if __name__ == '__main__':
    unittest.main()
