import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import profile_probe


class OneCpuProbeTests(unittest.TestCase):
    def test_explicit_case_and_role_selection(self):
        self.assertEqual(profile_probe.case_config('deny1'), (1, 1, 0))
        self.assertEqual(profile_probe.case_config('short5'), (5, 24, 0))
        self.assertEqual(profile_probe.case_config('short7'), (7, 24, 0))
        self.assertEqual(profile_probe.case_config('long7'), (7, 1, 24))
        self.assertEqual(profile_probe.selected_roles(5), ('provider_833', 'base_encoder'))
        for value in (None, '', 'long5', '7'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                profile_probe.case_config(value)
        with self.assertRaises(ValueError):
            profile_probe.selected_roles(True)

    def test_corpus_requires_25_ordered_invented_rows(self):
        value = {'schema': 'fdec-artificial-safety-smoke/v1', 'source': 'newly_invented',
                 'rows': [{'index': i, 'subject': 's', 'body': 'b'} for i in range(25)]}
        self.assertEqual(len(profile_probe.load_corpus(json.dumps(value))), 25)
        value['rows'][24]['index'] = 23
        with self.assertRaises(ValueError):
            profile_probe.load_corpus(json.dumps(value))
        value['rows'][24]['index'] = 24
        value['source'] = 'other'
        with self.assertRaises(ValueError):
            profile_probe.load_corpus(json.dumps(value))

    def test_used_corpus_is_bound_to_retained_source_digest(self):
        value = {'schema': 'fdec-artificial-safety-smoke/v1', 'source': 'newly_invented',
                 'rows': [{'index': i, 'subject': 's', 'body': 'b'} for i in range(25)]}
        data = json.dumps(value).encode()
        state = {'corpus_sha256': hashlib.sha256(data).hexdigest()}
        self.assertEqual(len(profile_probe.bound_corpus(data, state)), 25)
        with self.assertRaises(RuntimeError):
            profile_probe.bound_corpus(data + b' ', state)
        with self.assertRaises(RuntimeError):
            profile_probe.bound_corpus(data, {})

    def test_cpu_and_memory_limits_are_exact(self):
        with tempfile.TemporaryDirectory() as temp:
            group = Path(temp)
            for name, value in {'memory.max': str(3 * 1024**3), 'memory.swap.max': '0',
                                'cpu.max': '100000 100000'}.items():
                (group / name).write_text(value, encoding='ascii')
            profile_probe.check_one_cpu_limits(group)
            for name, invalid in (('cpu.max', '200000 100000'), ('cpu.max', 'max 100000'),
                                  ('memory.max', str(4 * 1024**3)), ('memory.swap.max', '1')):
                path = group / name
                before = path.read_text(encoding='ascii')
                path.write_text(invalid, encoding='ascii')
                with self.subTest(name=name, invalid=invalid), self.assertRaises(RuntimeError):
                    profile_probe.check_one_cpu_limits(group)
                path.write_text(before, encoding='ascii')

    def test_snapshot_preserves_reclaim_and_cpu_accounting(self):
        with tempfile.TemporaryDirectory() as temp:
            group = Path(temp)
            for name, value in {'memory.events': 'max 7\noom 0\noom_kill 0\n',
                                'cpu.stat': 'usage_usec 80\nuser_usec 60\nsystem_usec 20\n',
                                'memory.pressure': 'some avg10=0 total=9\nfull avg10=0 total=8\n',
                                'memory.peak': '1000'}.items():
                (group / name).write_text(value, encoding='ascii')
            snapshot = profile_probe.cgroup_snapshot(group)
            self.assertEqual(snapshot['memory_events']['max'], 7)
            self.assertEqual(snapshot['cpu_totals_us']['system_usec'], 20)
            self.assertEqual(snapshot['memory_pressure_totals_us'], {'some': 9, 'full': 8})
            (group / 'cpu.stat').write_text('usage_usec 80\n', encoding='ascii')
            with self.assertRaises(RuntimeError):
                profile_probe.cgroup_snapshot(group)

    def test_stage_cpu_deltas_and_memory_observations(self):
        with tempfile.TemporaryDirectory() as temp:
            group = Path(temp)
            for name, value in {'memory.current': '500', 'memory.stat': 'anon 200\nfile 300\nshmem 0\n',
                                'cpu.stat': 'usage_usec 80\nuser_usec 60\nsystem_usec 20\n'
                                            'nr_periods 2\nnr_throttled 1\nthrottled_usec 8\n'}.items():
                (group / name).write_text(value, encoding='ascii')
            before = profile_probe.stage_snapshot(group)
            self.assertEqual(before['memory_stat_bytes'], {'anon': 200, 'file': 300, 'shmem': 0})
            (group / 'cpu.stat').write_text('usage_usec 120\nuser_usec 90\nsystem_usec 30\n'
                                             'nr_periods 3\nnr_throttled 1\nthrottled_usec 8\n', encoding='ascii')
            after = profile_probe.stage_snapshot(group)
            delta = profile_probe.cpu_delta(before['cpu_totals_us'], after['cpu_totals_us'])
            self.assertEqual((delta['usage_usec'], delta['user_usec'], delta['system_usec']), (40, 30, 10))
            with self.assertRaises(RuntimeError):
                profile_probe.cpu_delta(after['cpu_totals_us'], before['cpu_totals_us'])
            changed = dict(after['cpu_totals_us'])
            del changed['throttled_usec']
            with self.assertRaises(RuntimeError):
                profile_probe.cpu_delta(before['cpu_totals_us'], changed)


if __name__ == '__main__':
    unittest.main()
