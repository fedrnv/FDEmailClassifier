import json
import unittest
import profile_probe


class ProfileProbeTests(unittest.TestCase):
    def test_all_role_combinations_and_invalid_masks(self):
        profiles = [profile_probe.selected_roles(mask) for mask in range(1, 8)]
        self.assertEqual(len(set(profiles)), 7)
        self.assertEqual(profiles[6], profile_probe.ROLES)
        for mask in (0, 8, True, 1.0, '1'):
            with self.assertRaises(ValueError):
                profile_probe.selected_roles(mask)

    def test_corpus_requires_all_ordered_invented_rows(self):
        corpus = {'schema': 'fdec-artificial-safety-smoke/v1', 'source': 'newly_invented',
                  'rows': [{'index': i, 'subject': 's', 'body': 'b'} for i in range(25)]}
        self.assertEqual(len(profile_probe.load_corpus(json.dumps(corpus))), 25)
        for change in ('source', 'missing', 'index', 'body'):
            candidate = json.loads(json.dumps(corpus))
            if change == 'source':
                candidate['source'] = 'unknown'
            elif change == 'missing':
                candidate['rows'].pop()
            elif change == 'index':
                candidate['rows'][3]['index'] = 2
            else:
                candidate['rows'][3]['body'] = None
            with self.subTest(change=change), self.assertRaises(ValueError):
                profile_probe.load_corpus(json.dumps(candidate))


if __name__ == '__main__':
    unittest.main()
