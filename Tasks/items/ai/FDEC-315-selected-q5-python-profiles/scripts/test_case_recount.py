import json
import unittest
import case_recount


def encoded(rows):
    return ('\n'.join(json.dumps(row) for row in rows) + '\n').encode()


class RecountTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {'kind': 'start', 'mask': 1, 'case': 'deny1', 'expected': 1, 'test_authority': True,
             'prepare_seconds': 1.0, 'startup_seconds': 0.1},
            {'kind': 'request', 'index': 0, 'outcome': 'rejected_unattributed', 'seconds': 0.5},
            {'kind': 'resource', 'memory_peak_bytes': 4096,
             'memory_events': {'max': 2, 'oom': 0, 'oom_kill': 0},
             'memory_pressure_totals_us': {'some': 10, 'full': 5}},
            {'kind': 'complete', 'requests': 1}]

    def test_denial_record_is_fully_accounted(self):
        _, outcomes, resource = case_recount.parse_records(encoded(self.rows), 'deny1', 1)
        self.assertEqual(outcomes, {0: 'rejected_unattributed'})
        self.assertEqual(resource['memory_events']['max'], 2)

    def test_incomplete_failure_and_oom_do_not_count(self):
        with self.assertRaises(ValueError):
            case_recount.parse_records(encoded(self.rows[:-1]), 'deny1', 1)
        self.rows[1]['index'] = 1
        with self.assertRaises(ValueError):
            case_recount.parse_records(encoded(self.rows), 'deny1', 1)
        self.rows[1]['index'] = 0
        self.rows[2]['memory_events']['oom_kill'] = 1
        with self.assertRaises(ValueError):
            case_recount.parse_records(encoded(self.rows), 'deny1', 1)

    def test_duplicate_keys_and_invalid_timings_are_rejected(self):
        self.rows[0]['startup_seconds'] = True
        with self.assertRaises(ValueError):
            case_recount.parse_records(encoded(self.rows), 'deny1', 1)
        raw = encoded(self.rows).replace(b'"kind": "request"', b'"kind": "request", "kind": "request"')
        with self.assertRaises(ValueError):
            case_recount.parse_records(raw, 'deny1', 1)


if __name__ == '__main__':
    unittest.main()
