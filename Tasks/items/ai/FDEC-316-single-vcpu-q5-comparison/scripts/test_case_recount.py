import copy
import json
import unittest

import case_recount


def encoded(rows):
    return ('\n'.join(json.dumps(row) for row in rows) + '\n').encode()


def stage(usage):
    return {'cpu_totals_us': {'usage_usec': usage, 'user_usec': usage, 'system_usec': 0,
                              'nr_throttled': usage},
            'memory_current_bytes': 400,
            'memory_stat_bytes': {'anon': 100, 'file': 300, 'shmem': 0}}


class RecountTests(unittest.TestCase):
    def setUp(self):
        phases = [stage(i) for i in (10, 20, 50, 80)]
        diff = lambda a, b: case_recount.cpu_delta(a['cpu_totals_us'], b['cpu_totals_us'])
        self.rows = [
            {'kind': 'start', 'mask': 1, 'case': 'deny1', 'expected': 1, 'threads': 1,
             'test_authority': True, 'prepare_seconds': 1.0, 'startup_seconds': 0.1},
            {'kind': 'request', 'index': 0, 'outcome': 'rejected_unattributed', 'seconds': 0.5},
            {'kind': 'resource', 'memory_peak_bytes': 4096,
             'memory_events': {'max': 2, 'oom': 0, 'oom_kill': 0},
             'memory_pressure_totals_us': {'some': 10, 'full': 5}, 'cpu_totals_us': stage(90)['cpu_totals_us'],
             'before_preparation': phases[0], 'before_requests': phases[1],
             'after_requests': phases[2], 'after_verification': phases[3],
             'preparation_cpu_delta_us': diff(phases[0], phases[1]),
             'requests_cpu_delta_us': diff(phases[1], phases[2])},
            {'kind': 'complete', 'requests': 1}]

    def test_denial_and_long_have_distinct_scopes(self):
        _, outcomes, resource = case_recount.parse_records(encoded(self.rows), 'deny1', 1)
        self.assertEqual(outcomes, {0: 'rejected_unattributed'})
        self.assertEqual(resource['memory_events']['max'], 2)
        long_rows = copy.deepcopy(self.rows)
        long_rows[0].update(case='long7', mask=7)
        long_rows[1].update(outcome='valid', result={})
        _, outcomes, _ = case_recount.parse_records(encoded(long_rows), 'long7', 7)
        self.assertEqual(outcomes, {0: 'valid'})
        with self.assertRaises(ValueError):
            case_recount.parse_records(encoded(long_rows), 'short7', 7)

    def test_incomplete_oom_and_wrong_thread_do_not_count(self):
        with self.assertRaises(ValueError):
            case_recount.parse_records(encoded(self.rows[:-1]), 'deny1', 1)
        self.rows[0]['threads'] = True
        with self.assertRaises(ValueError):
            case_recount.parse_records(encoded(self.rows), 'deny1', 1)
        self.rows[0]['threads'] = 1
        self.rows[2]['memory_peak_bytes'] = 3 * 1024**3 + 1
        case_recount.parse_records(encoded(self.rows), 'deny1', 1)
        self.rows[2]['memory_events']['oom_kill'] = 1
        with self.assertRaises(ValueError):
            case_recount.parse_records(encoded(self.rows), 'deny1', 1)

    def test_corrupted_resource_deltas_and_duplicate_keys_are_rejected(self):
        self.rows[2]['requests_cpu_delta_us']['usage_usec'] += 1
        with self.assertRaises(ValueError):
            case_recount.parse_records(encoded(self.rows), 'deny1', 1)
        self.setUp()
        raw = encoded(self.rows).replace(b'"kind": "request"', b'"kind": "request", "kind": "request"')
        with self.assertRaises(ValueError):
            case_recount.parse_records(raw, 'deny1', 1)


if __name__ == '__main__':
    unittest.main()
