import unittest
import compare_partial


def rows(spam='unknown', phishing='unknown', malware='unknown'):
    return [{'kind': 'request', 'index': index, 'outcome': 'valid', 'seconds': 1.0,
             'result': {'category': 'other', 'security': {'spam': spam, 'phishing': phishing, 'malware': malware}}}
            for index in range(24)]


class PartialTests(unittest.TestCase):
    def test_unknown_is_counted_and_not_replaced_by_clear(self):
        summary = compare_partial.summarize(rows(spam='clear'), rows(), 1)
        self.assertEqual(summary['identical_results'], 0)
        self.assertEqual(summary['identical_nonsecurity'], 24)
        self.assertEqual(summary['security_wire_equal']['spam'], 0)
        self.assertEqual(summary['security_availability'], {'spam': 'omitted', 'phishing': 'omitted', 'malware': 'unsupported'})
        self.assertEqual(summary['partial_security_counts']['spam']['unknown'], 24)
        self.assertEqual(summary['partial_security_counts']['spam']['clear'], 0)
        self.assertEqual(summary['security_wire_equal']['malware'], 24)

    def test_omitted_role_and_incomplete_pairs_are_rejected(self):
        with self.assertRaises(ValueError):
            compare_partial.summarize(rows(), rows(spam='clear'), 1)
        with self.assertRaises(ValueError):
            compare_partial.summarize(rows(), rows(malware='clear'), 4)
        with self.assertRaises(ValueError):
            compare_partial.summarize(rows(), rows()[:-1], 4)
        partial = rows()
        partial[1]['index'] = 0
        with self.assertRaises(ValueError):
            compare_partial.summarize(rows(), partial, 4)

    def test_present_security_role_can_differ(self):
        summary = compare_partial.summarize(rows(spam='flagged'), rows(spam='clear'), 4)
        self.assertEqual(summary['partial_security_counts']['spam']['clear'], 24)
        self.assertEqual(summary['security_wire_equal']['spam'], 0)
        self.assertEqual(summary['security_availability']['spam'], 'selected')


if __name__ == '__main__':
    unittest.main()
