#!/usr/bin/env python3
"""Synthetic tests for the prior-corpus pairing boundary."""
import copy
import protected_inputs
import unittest


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.q5 = {'schema': 'fdec-artificial-safety-smoke/v1', 'source': 'newly_invented',
                   'rows': [{'index': i, 'subject': 'invented'} for i in range(24)]}
        self.adaptive = copy.deepcopy(self.q5)
        self.adaptive['rows'].append({'index': 24, 'subject': 'invented long'})

    def test_exact_prior_inputs(self):
        self.assertTrue(protected_inputs.matching_corpora(self.q5, self.adaptive))

    def test_changed_misordered_and_noninvented_rejected(self):
        for mutate in (
            lambda x: x['rows'][3].update(subject='changed'),
            lambda x: x['rows'][3].update(index=5),
            lambda x: x.update(source='other'),
            lambda x: x['rows'].pop(),
        ):
            value = copy.deepcopy(self.adaptive)
            mutate(value)
            self.assertFalse(protected_inputs.matching_corpora(self.q5, value))


if __name__ == '__main__':
    unittest.main()
