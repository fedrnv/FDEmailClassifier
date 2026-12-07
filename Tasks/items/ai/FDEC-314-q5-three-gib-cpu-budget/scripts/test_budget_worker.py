#!/usr/bin/env python3
"""Synthetic controls for retained comparison data and partial failures."""
import copy
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest import mock
import budget_worker


class WorkerTests(unittest.TestCase):
    def test_artifacts_match_case_proof_and_tampering_is_rejected(self):
        values = {'case.log': b'log', 'results.jsonl': b'result', 'corpus.json': b'corpus'}
        proof = {field: hashlib.sha256(values[name]).hexdigest() for name, field in
                 (('case.log', 'log_sha256'), ('results.jsonl', 'output_sha256'), ('corpus.json', 'corpus_sha256'))}
        runner = SimpleNamespace(read_bounded=lambda path, _limit: values[path.name])
        with mock.patch.object(budget_worker.os.path, 'lexists', return_value=True):
            budget_worker.bound_outputs(Path('/synthetic'), proof, runner)
            values['results.jsonl'] = b'changed'
            with self.assertRaises(RuntimeError):
                budget_worker.bound_outputs(Path('/synthetic'), proof, runner)

    def test_failed_baseline_cannot_be_reinterpreted_as_pairable(self):
        report = {'case_complete': True, 'pairing_eligible': True, 'full_path_pairing_eligible': True}
        failed_report = {key: False for key in report}
        case = {'metrics': {'outcome': 'failure', 'returncode': 1}, 'report': failed_report}
        candidate = copy.deepcopy(report)
        budget_worker.match_retained_report(candidate, case)
        self.assertEqual(candidate, failed_report)
        case['report'] = report
        with self.assertRaises(RuntimeError):
            budget_worker.match_retained_report(copy.deepcopy(report), case)

    def test_baseline_requires_exact_inputs_and_corpus(self):
        case = {'inputs': {'counter': 1}, 'corpus_sha256': 'a' * 64}
        budget_worker.match_baseline_inputs(case, copy.deepcopy(case))
        for bad in ({'inputs': {'counter': True}, 'corpus_sha256': 'a' * 64},
                    {'inputs': {'counter': 1}, 'corpus_sha256': 'b' * 64},
                    {'inputs': {}, 'corpus_sha256': None}):
            with self.assertRaises(RuntimeError):
                budget_worker.match_baseline_inputs(case, bad)

    def test_matched_synthetic_case_counts_all_pairs(self):
        prior_scripts = Path(__file__).resolve().parents[2] / 'FDEC-313-q5-adaptive-cpu-comparison' / 'scripts'
        sys.path.insert(0, str(prior_scripts))
        try:
            import case_accounting
            import case_io
            import test_case_accounting
            corpus, rows, log = test_case_accounting.fixture()
            data = b''.join(json.dumps(row).encode() + b'\n' for row in rows)
            files = {'results.jsonl': data, 'case.log': log.encode()}
            runner = SimpleNamespace(read_bounded=lambda path, _limit: files[path.name])
            with mock.patch.object(budget_worker.os.path, 'lexists', return_value=True):
                result = budget_worker.compare('short', corpus, json.loads, case_io, case_accounting, runner)
            self.assertEqual(result['validated_pairs'], 24)
            self.assertEqual(result['structurally_equal_pairs'], 24)
            self.assertEqual(result['security_equal_pairs'], 24)
        finally:
            sys.path.remove(str(prior_scripts))


if __name__ == '__main__':
    unittest.main()
