import unittest
from unittest.mock import patch
import case_supervisor as supervisor


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.intent = {'schema': 'fdec315-case-intent/v1', 'case': '1', 'nonce': 'a' * 64}
        self.ready = {'schema': 'fdec315-case-gate/v1', 'case': '1', 'nonce': 'a' * 64, 'pid': 123,
                      'invocation': 'b' * 32,
                      'binding': {'wheel': 'c' * 64, 'native': 'd' * 64, 'wrapper': 'e' * 64, 'ledger': 'f' * 64}}
        self.status = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'running',
                       'InvocationID': 'b' * 32, 'MainPID': '123',
                       'ControlGroup': '/system.slice/fdec315-case-1-v1.service', 'MemoryMax': '9663676416',
                       'MemorySwapMax': '0', 'CPUQuotaPerSecUSec': '2s', 'TasksMax': '128',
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

    def test_receipt_binds_trace_results_and_gate(self):
        gate, trace, records = b'gate', b'trace', b'records'
        receipt = {'schema': 'fdec315-case-receipt/v1', 'case': '1', 'nonce': self.intent['nonce'],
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
        live = dict(self.status, ControlGroup='/system.slice/fdec315-case-selftestgate-v1.service')
        ready_bytes = encode(ready)
        trace = b''
        receipt = encode({'schema': 'fdec315-case-receipt/v1', 'case': 'selftestgate', 'nonce': intent['nonce'],
                          'pid': ready['pid'], 'invocation': ready['invocation'], 'binding': ready['binding'],
                          'gate_sha256': supervisor.sha(ready_bytes), 'trace_sha256': supervisor.sha(trace),
                          'records_sha256': supervisor.sha(b''), 'synthetic': True})
        start = {'nonce': intent['nonce'], 'pid': ready['pid'], 'invocation': ready['invocation'],
                 'ready_sha256': supervisor.sha(ready_bytes), 'bootstrap_sha256': supervisor.BOOTSTRAP_SHA,
                 'python_sha256': supervisor.PYTHON_SHA, 'private_network_observed': True, 'status': live}
        status = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited', 'Result': 'success',
                  'ExecMainCode': '1', 'ExecMainStatus': '0', 'InvocationID': ready['invocation'], 'ControlGroup': ''}
        terminal = {'schema': 'fdec315-host-terminal/v1', 'case': 'selftestgate', 'invocation': ready['invocation'],
                    'pid': ready['pid'], 'nonce': intent['nonce'], 'receipt_sha256': supervisor.sha(receipt),
                    'trace_sha256': supervisor.sha(trace), 'records_sha256': supervisor.sha(b''),
                    'recount_sha256': None, 'status': status, 'cgroup_state': 'absent'}
        files = {'intent.json': encode(intent), 'ready.json': ready_bytes, 'gate.json': ready_bytes,
                 'host-start.json': encode(start), 'trace.log': trace, 'receipt.json': receipt,
                 'host-terminal.json': encode(terminal)}
        with patch.object(supervisor, 'read', side_effect=lambda path, *args, **kwargs: files[path.name]), \
             patch.object(supervisor, 'installed_binding', return_value=ready['binding']), \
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
