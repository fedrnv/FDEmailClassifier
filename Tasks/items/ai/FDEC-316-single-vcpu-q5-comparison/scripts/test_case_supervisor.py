import unittest
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
import case_supervisor as supervisor


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.intent = {'schema': 'fdec316-case-intent/v1', 'case': 'short5', 'nonce': 'a' * 64}
        self.ready = {'schema': 'fdec316-case-gate/v1', 'case': 'short5', 'nonce': 'a' * 64, 'pid': 123,
                      'invocation': 'b' * 32,
                      'binding': {'wheel': 'c' * 64, 'native': 'd' * 64, 'wrapper': 'e' * 64, 'ledger': 'f' * 64}}
        self.status = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'running',
                       'InvocationID': 'b' * 32, 'MainPID': '123',
                       'ControlGroup': '/system.slice/fdec316-case-short5-v1.service', 'MemoryMax': '3221225472',
                       'MemorySwapMax': '0', 'CPUQuotaPerSecUSec': '1s', 'TasksMax': '128',
                       'LimitCORE': '0', 'PrivateNetwork': 'yes', 'RestrictAddressFamilies': 'AF_ALG'}

    def test_gate_requires_exact_process_invocation_and_limits(self):
        supervisor.validate_ready(self.intent, self.ready, self.status)
        for key, value in (('MainPID', '124'), ('InvocationID', 'c' * 32), ('MemorySwapMax', '1'),
                           ('PrivateNetwork', 'no'), ('SubState', 'exited')):
            altered = dict(self.status, **{key: value})
            with self.subTest(key=key), self.assertRaises(ValueError):
                supervisor.validate_ready(self.intent, self.ready, altered)
        with self.assertRaises(ValueError):
            supervisor.validate_ready(dict(self.intent, nonce='z' * 64), self.ready, self.status)

    def test_only_absent_or_successful_exited_units_are_quiescent(self):
        absent = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead',
                  'ControlGroup': '', 'InvocationID': ''}
        exited = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited', 'Result': 'success',
                  'ExecMainCode': '1', 'ExecMainStatus': '0', 'ControlGroup': '', 'InvocationID': 'b' * 32}
        supervisor.validate_quiescent(absent)
        supervisor.validate_quiescent(exited)
        for altered in (dict(exited, SubState='running'), dict(exited, ActiveState='activating'),
                        dict(exited, Result='failed'), dict(exited, ControlGroup='/system.slice/live'),
                        dict(absent, InvocationID='b' * 32)):
            with self.subTest(altered=altered), self.assertRaises(RuntimeError):
                supervisor.validate_quiescent(altered)

    def test_existing_cgroup_must_report_unpopulated(self):
        with tempfile.TemporaryDirectory() as temp:
            group = Path(temp) / 'unit'
            supervisor.assert_empty_group(group)
            group.mkdir()
            events = group / 'cgroup.events'
            events.write_text('populated 0\nfrozen 0\n', encoding='ascii')
            supervisor.assert_empty_group(group)
            events.write_text('populated 1\nfrozen 0\n', encoding='ascii')
            with self.assertRaises(RuntimeError):
                supervisor.assert_empty_group(group)
            events.unlink()
            with self.assertRaises(OSError):
                supervisor.assert_empty_group(group)

    def test_start_requires_order_and_refuses_existing_active_marker(self):
        with patch.object(supervisor, 'verify_completed') as completed, \
             patch.object(supervisor, 'service', return_value={'LoadState': 'not-found'}):
            supervisor.require_case_order('short5')
            self.assertEqual([call.args[0] for call in completed.call_args_list],
                             ['selftestgate', 'deny1', 'short7'])
        with patch.object(supervisor, 'verify_completed'), \
             patch.object(supervisor, 'service', return_value={'LoadState': 'loaded'}):
            with self.assertRaises(RuntimeError):
                supervisor.require_case_order('short5')
        with tempfile.TemporaryDirectory() as temp:
            active = Path(temp) / 'active.json'
            active.write_text('{}', encoding='ascii')
            with patch.object(supervisor, 'ACTIVE', active), \
                 patch.object(supervisor, 'check_quiescent') as quiescent, self.assertRaises(RuntimeError):
                supervisor.start('short7')
            quiescent.assert_not_called()

    def test_partial_records_keep_prefix_and_explicit_unrun_without_sensitive_output(self):
        rows = [
            {'kind': 'start', 'case': 'short5', 'mask': 5, 'expected': 24, 'threads': 1, 'test_authority': True},
            {'kind': 'request', 'index': 0, 'outcome': 'valid', 'seconds': 1, 'result': {'private': 'synthetic'}},
            {'kind': 'request', 'index': 1, 'outcome': 'error', 'seconds': 2},
            {'kind': 'unrun', 'first_index': 2, 'count': 22}]
        data = b''.join(supervisor.canonical(row) + b'\n' for row in rows)
        parsed = supervisor.partial_records(data, 'short5')
        self.assertEqual(parsed['outcomes'], {0: 'valid', 1: 'error'})
        self.assertEqual(parsed['unrun'], set(range(2, 24)))
        truncated = supervisor.partial_records(data + b'{', 'short5')
        self.assertTrue(truncated['record_truncated'])
        self.assertEqual(truncated['unrun'], set())
        rows[0]['mask'] = True
        self.assertTrue(supervisor.partial_records(supervisor.canonical(rows[0]) + b'\n', 'short5')['record_invalid'])
        rows[0]['mask'] = 5
        deep = supervisor.canonical(rows[0]) + b'\n' + b'[' * 2000 + b'0' + b']' * 2000 + b'\n'
        self.assertTrue(supervisor.partial_records(deep, 'short5')['record_invalid'])

    def test_partial_role_trace_never_claims_an_unchecked_schema(self):
        rows = [{'kind': 'start', 'case': 'long7', 'mask': 7, 'expected': 1, 'threads': 1, 'test_authority': True},
                {'kind': 'request', 'index': 0, 'outcome': 'valid', 'seconds': 1, 'result': {}}]
        parsed = supervisor.partial_records(b''.join(supervisor.canonical(row) + b'\n' for row in rows), 'long7')

        class FakeTrace:
            @staticmethod
            def account_prefix(trace, mask, expected, outcomes, unrun, denial=False):
                assert trace == b'complete role trace' and mask == 7 and expected == 1 and outcomes == {0: 'valid'}
                return {'completed': 1, 'full_paths': 1, 'guard_denials': 0, 'fallbacks': 0,
                        'retries': 0, 'explicit_unrun': 0}

        result = supervisor.partial_trace_summary(FakeTrace, b'complete role trace', parsed, 'long7')
        self.assertEqual(result['trace_full_paths'], 1)
        self.assertEqual(result['schema_valid_confirmed'], 0)
        self.assertEqual(result['unconfirmed'], 1)

        class IncompleteTrace:
            @staticmethod
            def account_prefix(*args, **kwargs):
                return {'completed': 0, 'full_paths': 0, 'guard_denials': 0, 'fallbacks': 0,
                        'retries': 0, 'explicit_unrun': 0, 'trailing_partial': True, 'malformed_prefix': True}

        result = supervisor.partial_trace_summary(IncompleteTrace, b'truncated trace', parsed, 'long7')
        self.assertEqual(result['trace_validation'], 'incomplete_or_malformed')
        self.assertTrue(result['trace_trailing_partial'])
        self.assertTrue(result['trace_malformed_prefix'])

        class InvalidTrace:
            @staticmethod
            def account_prefix(*args, **kwargs):
                raise ValueError('bad trace')

        result = supervisor.partial_trace_summary(InvalidTrace, b'bad', parsed, 'long7')
        self.assertEqual(result['trace_validation'], 'validation_failed')
        self.assertEqual(result['unconfirmed'], 1)

        class OpenInputTrace:
            @staticmethod
            def account_prefix(*args, **kwargs):
                return {'completed': 0, 'full_paths': 0, 'guard_denials': 0, 'fallbacks': 0,
                        'retries': 0, 'explicit_unrun': 0, 'trailing_partial': False, 'malformed_prefix': False}

        result = supervisor.partial_trace_summary(OpenInputTrace, b'input begin\nphase first\n', parsed, 'long7')
        self.assertEqual(result['trace_validation'], 'prefix_accounted_with_unconfirmed_tail')
        self.assertEqual(result['trace_tail_unconfirmed'], 1)

    def test_partial_resource_snapshot_is_aggregated_without_extra_fields(self):
        rows = [{'kind': 'start', 'case': 'long7', 'mask': 7, 'expected': 1, 'threads': 1, 'test_authority': True},
                {'kind': 'request', 'index': 0, 'outcome': 'valid', 'seconds': 1, 'result': {}},
                {'kind': 'resource', 'memory_peak_bytes': 100, 'memory_events': {'max': 2, 'oom': 0, 'oom_kill': 0},
                 'memory_pressure_totals_us': {'some': 3, 'full': 1},
                 'cpu_totals_us': {'usage_usec': 8, 'user_usec': 6, 'system_usec': 2},
                 'private_extra': 'synthetic-private-sentinel'}]
        data = b''.join(supervisor.canonical(row) + b'\n' for row in rows)
        snapshot = supervisor.partial_records(data, 'long7')['reported_resource']
        self.assertEqual(snapshot['memory_events']['max'], 2)
        self.assertNotIn('private_extra', snapshot)

    def test_failure_retains_active_marker_and_never_publishes_private_records(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            folder = root / 'case-short5-v1'
            folder.mkdir()
            active = root / 'active.json'
            intent = {'schema': 'fdec316-case-intent/v1', 'case': 'short5', 'nonce': 'a' * 64}
            active.write_bytes(supervisor.canonical(intent))
            (folder / 'records.jsonl').write_bytes(b'synthetic-private-sentinel\n')
            (folder / 'trace.log').write_bytes(b'')
            status = {'LoadState': 'loaded', 'ActiveState': 'failed', 'SubState': 'failed',
                      'ControlGroup': '', 'InvocationID': 'b' * 32, 'Result': 'oom-kill'}
            with patch.object(supervisor, 'ROOT', root), patch.object(supervisor, 'ACTIVE', active), \
                 patch.object(supervisor, 'service', return_value=status), \
                 patch.object(supervisor, 'assert_empty_group'), \
                 patch.object(supervisor, 'read', side_effect=lambda path, *args, **kwargs: path.read_bytes()), \
                 patch.object(supervisor, 'save', side_effect=lambda path, data: path.write_bytes(data)):
                supervisor.failure('short5')
                supervisor.failure('short5')
            self.assertTrue(active.exists())
            report = (folder / 'failure-v1.json').read_bytes()
            self.assertNotIn(b'synthetic-private-sentinel', report)
            observed = json.loads(report)
            self.assertFalse(observed['host_gate_bound'])
            self.assertEqual(observed['accounting']['unconfirmed'], 24)
            self.assertIsNone(observed['memory_events'])

    def test_failure_before_directory_preserves_marker_and_private_proof(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            active = root / 'active.json'
            intent = {'schema': 'fdec316-case-intent/v1', 'case': 'short7', 'nonce': 'a' * 64}
            active.write_bytes(supervisor.canonical(intent))
            status = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead',
                      'ControlGroup': '', 'InvocationID': ''}
            with patch.object(supervisor, 'ROOT', root), patch.object(supervisor, 'ACTIVE', active), \
                 patch.object(supervisor, 'service', return_value=status), \
                 patch.object(supervisor, 'assert_empty_group'), \
                 patch.object(supervisor, 'read', side_effect=lambda path, *args, **kwargs: path.read_bytes()), \
                 patch.object(supervisor, 'save', side_effect=lambda path, data: path.write_bytes(data)):
                supervisor.failure('short7')
            self.assertTrue(active.exists())
            report = json.loads((root / 'failure-short7-before-directory-v1.json').read_bytes())
            self.assertFalse(report['case_directory_available'])
            self.assertEqual(report['accounting']['unconfirmed'], 24)

    def test_failure_keeps_reported_resource_when_trace_is_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            folder = root / 'case-long7-v1'
            folder.mkdir()
            active = root / 'active.json'
            intent = {'schema': 'fdec316-case-intent/v1', 'case': 'long7', 'nonce': 'a' * 64}
            intent_bytes = supervisor.canonical(intent)
            active.write_bytes(intent_bytes)
            (folder / 'intent.json').write_bytes(intent_bytes)
            ready = {'pid': 123, 'invocation': 'b' * 32}
            ready_bytes = supervisor.canonical(ready)
            (folder / 'ready.json').write_bytes(ready_bytes)
            (folder / 'gate.json').write_bytes(ready_bytes)
            start = {'schema': 'fdec316-host-start/v1', 'nonce': intent['nonce'], 'pid': 123,
                     'invocation': ready['invocation'], 'ready_sha256': supervisor.sha(ready_bytes),
                     'bootstrap_sha256': supervisor.BOOTSTRAP_SHA, 'python_sha256': supervisor.PYTHON_SHA,
                     'private_network_observed': True, 'status': {}}
            (folder / 'host-start.json').write_bytes(supervisor.canonical(start))
            rows = [{'kind': 'start', 'case': 'long7', 'mask': 7, 'expected': 1, 'threads': 1, 'test_authority': True},
                    {'kind': 'request', 'index': 0, 'outcome': 'valid', 'seconds': 1, 'result': {}},
                    {'kind': 'resource', 'memory_peak_bytes': 100,
                     'memory_events': {'max': 2, 'oom': 0, 'oom_kill': 0},
                     'memory_pressure_totals_us': {'some': 3, 'full': 1},
                     'cpu_totals_us': {'usage_usec': 8, 'user_usec': 6, 'system_usec': 2}}]
            (folder / 'records.jsonl').write_bytes(b''.join(supervisor.canonical(row) + b'\n' for row in rows))
            status = {'LoadState': 'loaded', 'ActiveState': 'failed', 'SubState': 'failed',
                      'ControlGroup': '', 'InvocationID': ready['invocation'], 'Result': 'exit-code'}
            with patch.object(supervisor, 'ROOT', root), patch.object(supervisor, 'ACTIVE', active), \
                 patch.object(supervisor, 'service', return_value=status), \
                 patch.object(supervisor, 'assert_empty_group'), patch.object(supervisor, 'validate_ready'), \
                 patch.object(supervisor, 'read', side_effect=lambda path, *args, **kwargs: path.read_bytes()), \
                 patch.object(supervisor, 'save', side_effect=lambda path, data: path.write_bytes(data)):
                supervisor.failure('long7')
            report = json.loads((folder / 'failure-v1.json').read_bytes())
            self.assertTrue(report['host_gate_bound'])
            self.assertEqual(report['accounting']['trace_validation'], 'missing_trace')
            self.assertEqual(report['reported_resource']['memory_events']['max'], 2)
            self.assertTrue(active.exists())

    def test_receipt_binds_trace_results_and_gate(self):
        gate, trace, records = b'gate', b'trace', b'records'
        receipt = {'schema': 'fdec316-case-receipt/v1', 'case': 'short5', 'nonce': self.intent['nonce'],
                   'pid': 123, 'invocation': self.ready['invocation'], 'binding': self.ready['binding'],
                   'gate_sha256': supervisor.sha(gate), 'trace_sha256': supervisor.sha(trace),
                   'records_sha256': supervisor.sha(records), 'synthetic': False}
        supervisor.validate_receipt(self.intent, self.ready, gate, receipt, trace, records, False)
        for changed in (dict(receipt, pid=124), dict(receipt, nonce='b' * 64), dict(receipt, synthetic=True)):
            with self.assertRaises(ValueError):
                supervisor.validate_receipt(self.intent, self.ready, gate, changed, trace, records, False)
        with self.assertRaises(ValueError):
            supervisor.validate_receipt(self.intent, self.ready, gate, receipt, trace + b'x', records, False)

    def test_completed_synthetic_control_rejects_changed_receipt_or_terminal(self):
        encode = supervisor.canonical
        intent = dict(self.intent, case='selftestgate')
        ready = dict(self.ready, case='selftestgate')
        live = dict(self.status, ControlGroup='/system.slice/fdec316-case-selftestgate-v1.service')
        ready_bytes = encode(ready)
        trace = b''
        receipt = encode({'schema': 'fdec316-case-receipt/v1', 'case': 'selftestgate', 'nonce': intent['nonce'],
                          'pid': ready['pid'], 'invocation': ready['invocation'], 'binding': ready['binding'],
                          'gate_sha256': supervisor.sha(ready_bytes), 'trace_sha256': supervisor.sha(trace),
                          'records_sha256': supervisor.sha(b''), 'synthetic': True})
        start = {'nonce': intent['nonce'], 'pid': ready['pid'], 'invocation': ready['invocation'],
                 'ready_sha256': supervisor.sha(ready_bytes), 'bootstrap_sha256': supervisor.BOOTSTRAP_SHA,
                 'python_sha256': supervisor.PYTHON_SHA, 'private_network_observed': True, 'status': live}
        status = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited', 'Result': 'success',
                  'ExecMainCode': '1', 'ExecMainStatus': '0', 'InvocationID': ready['invocation'], 'ControlGroup': ''}
        terminal = {'schema': 'fdec316-host-terminal/v1', 'case': 'selftestgate', 'invocation': ready['invocation'],
                    'pid': ready['pid'], 'nonce': intent['nonce'], 'receipt_sha256': supervisor.sha(receipt),
                    'trace_sha256': supervisor.sha(trace), 'records_sha256': supervisor.sha(b''),
                    'recount_sha256': None, 'status': status, 'cgroup_state': 'absent'}
        files = {'intent.json': encode(intent), 'ready.json': ready_bytes, 'gate.json': ready_bytes,
                 'host-start.json': encode(start), 'trace.log': trace, 'receipt.json': receipt,
                 'host-terminal.json': encode(terminal)}
        with patch.object(supervisor, 'read', side_effect=lambda path, *args, **kwargs: files[path.name]), \
             patch.object(supervisor, 'installed_binding', return_value=ready['binding']), \
             patch.object(supervisor, 'check_empty_pycache'), \
             patch.object(supervisor, 'service', return_value=status):
            supervisor.verify_completed('selftestgate')
            files['receipt.json'] = receipt + b' '
            with self.assertRaises((ValueError, RuntimeError)):
                supervisor.verify_completed('selftestgate')
            files['receipt.json'] = receipt
            terminal['status'] = dict(status, Result='failed')
            files['host-terminal.json'] = encode(terminal)
            with self.assertRaises(RuntimeError):
                supervisor.verify_completed('selftestgate')


if __name__ == '__main__':
    unittest.main()
