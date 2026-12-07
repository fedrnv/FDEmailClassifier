import unittest
import verify_prior


class LimitsTests(unittest.TestCase):
    def test_isolation_limits_fail_closed(self):
        self.assertTrue(verify_prior.limits_ok('9663676416', '0', '200000 100000', '128'))
        for values in (('max', '0', '200000 100000', '128'),
                       ('9663676416', '1', '200000 100000', '128'),
                       ('9663676416', '0', 'max 100000', '128'),
                       ('9663676416', '0', '300000 100000', '128'),
                       ('9663676416', '0', '200000 100000', '129')):
            with self.subTest(values=values):
                self.assertFalse(verify_prior.limits_ok(*values))


if __name__ == '__main__':
    unittest.main()
