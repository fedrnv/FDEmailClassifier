import unittest
import json
import compare_profile7


def rows(outcome):
    return [{'kind': 'request', 'index': index, 'outcome': outcome, 'seconds': 1.0,
             'result': {'security': {'spam': 'unknown', 'phishing': 'clear', 'malware': 'unknown'},
                        'status': 'unknown'}} for index in range(24)]


class PairedTests(unittest.TestCase):
    def test_baseline_receipt_and_terminal_are_bound(self):
        encode = lambda obj: json.dumps(obj, sort_keys=True).encode()
        digest = compare_profile7.sha
        results, corpus = b'results', b'corpus'
        identity = {'nonce': 'a' * 64, 'manifest': compare_profile7.BASELINE_MANIFEST, 'invocation': 'c' * 32}
        unit = 'fdec313-case-small-v1'
        gate = encode({'schema': 'fdec313-stage-gate/v1', 'unit': unit, 'pid': 42, **identity})
        case = encode({'schema': 'fdec313-case/v1', 'phase': 'complete', 'mode': 'small',
                       'metrics': {'outcome': 'success', 'returncode': 0},
                       'report': {'case_complete': True, 'pairing_eligible': True,
                                  'full_path_pairing_eligible': True, 'all_roles_completed': 24},
                       'output_sha256': digest(results), 'corpus_sha256': digest(corpus)})
        receipt = encode({'schema': 'fdec313-case-completion/v1', 'phase': 'accounted',
                          'unit': unit, 'pid': 42, **identity, 'case_sha256': digest(case)})
        terminal_obj = {'schema': 'fdec313-stage-terminal/v1', 'phase': 'complete', 'unit': unit,
                        **identity, 'case_sha256': digest(case), 'artifact_sha256': digest(receipt),
                        'gate_sha256': digest(gate), 'cgroup_state': 'absent',
                        'terminal_state': {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                                           'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                                           'ControlGroup': '', 'InvocationID': identity['invocation']}}
        terminal = encode(terminal_obj)
        values = [case, receipt, terminal, gate, results, corpus]
        compare_profile7.verify_baseline(*values)
        for index in (0, 1, 3, 4, 5):
            altered = values.copy()
            altered[index] += b' '
            with self.assertRaises((ValueError, json.JSONDecodeError)):
                compare_profile7.verify_baseline(*altered)
        terminal_obj['terminal_state']['Result'] = 'failed'
        values[2] = encode(terminal_obj)
        with self.assertRaises(ValueError):
            compare_profile7.verify_baseline(*values)

    def test_exact_pairs_and_security_difference(self):
        old, current = rows('schema_valid'), rows('valid')
        self.assertEqual(compare_profile7.pairs(old, current)['identical_results'], 24)
        current[2]['result']['security']['spam'] = 'clear'
        result = compare_profile7.pairs(old, current)
        self.assertEqual((result['identical_results'], result['identical_security']), (23, 23))

    def test_missing_reordered_or_invalid_results_fail(self):
        old, current = rows('schema_valid'), rows('valid')
        with self.assertRaises(ValueError):
            compare_profile7.pairs(old, current[:-1])
        current[1]['index'] = 0
        with self.assertRaises(ValueError):
            compare_profile7.pairs(old, current)
        current[1]['index'] = 1
        current[1]['result']['security']['spam'] = 'safe'
        with self.assertRaises(ValueError):
            compare_profile7.pairs(old, current)


if __name__ == '__main__':
    unittest.main()
