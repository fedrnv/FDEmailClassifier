#!/usr/bin/env python3
"""Synthetic paired counts, incomplete runs and private-output controls."""
import copy
import json
import unittest
import case_aggregate


def case(indices):
    valid = {index: {'security': {'spam': 'unknown'}, 'label': 'private-result'} for index in indices}
    return {'report': {'observed': len(indices), 'schema_valid': len(indices), 'all_roles_completed': len(indices),
                       'errors': 0, 'invalid': 0, 'missing': 0, 'fallback': 0, 'trace_unconfirmed': 0,
                       'case_complete': True, 'cache_confirmed': True,
                       'pairing_eligible': True, 'full_path_pairing_eligible': True},
            'valid': valid, 'rows': [{'kind': 'start', 'preparation_seconds': 1.0, 'startup_seconds': 2.0}]
                      + [{'kind': 'request', 'index': index, 'seconds': 3.0, 'rss_kib': 10, 'hwm_kib': 12}
                         for index in indices],
            'metrics': {'outcome': 'success', 'returncode': 0, 'elapsed_seconds': 4.0, 'child_peak_rss_bytes': 5},
            'resources': {'cgroup_peak_bytes': 6, 'memory_events': {'oom': 0}}, 'log': ''}


class AggregateTests(unittest.TestCase):
    def test_exact_paired_denominators_without_individual_results(self):
        cases = {'small': case(range(24)), 'large': case(range(24)), 'adaptive': case([24]), 'long': case([24])}
        cases['adaptive']['log'] = ('FDEC313 phase=large_open_done owners=1 millis=3\n'
                                    'FDEC313 phase=restore_done owners=1 context=1280 millis=4')
        result = case_aggregate.aggregate(cases)
        self.assertEqual(result['short_pair']['pairs_with_identical_result'], 24)
        self.assertEqual(result['long_pair']['pairs_with_identical_security'], 1)
        self.assertEqual(result['short_pair']['security_fields']['spam']['comparable_pairs'], 24)
        self.assertEqual(result['short_pair']['security_fields']['spam']['transitions']['unknown_to_unknown'], 24)
        self.assertNotIn('transitions', result['long_pair']['security_fields']['spam'])
        self.assertEqual(result['cases']['adaptive']['large_open_millis'], 3)
        self.assertEqual(result['cases']['adaptive']['restore_millis'], 4)
        self.assertNotIn('private-result', json.dumps(result))
        result['long_pair']['private-sentinel'] = 'long-private-outcome'
        result['cases']['adaptive']['private-sentinel'] = 'long-private-outcome'
        public = case_aggregate.public_summary(result)
        self.assertNotIn('long-private-outcome', json.dumps(public))
        self.assertNotIn('long_pair', public)

    def test_inconsistent_full_path_cannot_be_reported_as_complete(self):
        cases = {'small': case(range(24)), 'large': case(range(24)), 'adaptive': case([24]), 'long': case([24])}
        cases['large']['report']['all_roles_completed'] = 23
        cases['large']['report']['fallback'] = 1
        result = case_aggregate.aggregate(cases)
        self.assertTrue(result['short_pair']['complete_pairing_eligible'])
        self.assertFalse(result['short_pair']['full_path_pairing_eligible'])
        cases['large']['report']['missing'] = 1
        self.assertFalse(case_aggregate.aggregate(cases)['short_pair']['complete_pairing_eligible'])

    def test_partial_and_changed_results_do_not_become_full_equivalence(self):
        cases = {'small': case(range(24)), 'large': case(range(24)), 'adaptive': case([24]), 'long': case([24])}
        del cases['large']['valid'][1]
        cases['large']['valid'][2]['security']['spam'] = 'clear'
        cases['large']['resources']['memory_events']['private-sentinel'] = 'private-result'
        result = case_aggregate.aggregate(cases)
        self.assertEqual(result['short_pair']['validated_pairs'], 23)
        self.assertEqual(result['short_pair']['pairs_with_identical_security'], 22)
        self.assertEqual(result['short_pair']['security_fields']['spam']['transitions']['unknown_to_clear'], 1)
        self.assertFalse(result['short_pair']['complete_pairing_eligible'])
        self.assertFalse(result['short_pair']['full_path_pairing_eligible'])
        self.assertNotIn('private-result', json.dumps(result))
        broken = copy.deepcopy(cases)
        broken['small']['rows'][1]['seconds'] = float('nan')
        with self.assertRaises(ValueError):
            case_aggregate.aggregate(broken)


if __name__ == '__main__':
    unittest.main()
