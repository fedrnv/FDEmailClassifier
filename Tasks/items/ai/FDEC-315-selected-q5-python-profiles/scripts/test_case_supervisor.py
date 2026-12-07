import unittest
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


if __name__ == '__main__':
    unittest.main()
