import unittest
import compare_profile7


def rows(outcome):
    return [{'kind': 'request', 'index': index, 'outcome': outcome, 'seconds': 1.0,
             'result': {'security': {'spam': 'unknown', 'phishing': 'clear', 'malware': 'unknown'},
                        'status': 'unknown'}} for index in range(24)]


class PairedTests(unittest.TestCase):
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
