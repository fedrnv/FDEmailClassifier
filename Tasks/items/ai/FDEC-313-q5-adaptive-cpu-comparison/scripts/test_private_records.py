#!/usr/bin/env python3
"""Check preparation binding using only invented in-memory bytes."""
import hashlib
import json
import unittest
import private_records


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.guard, self.corpus = b'invented guard', b'invented corpus'
        self.state = {'q5': {'checked': True}, 'adaptive': {'checked': True},
                      'corpus_sha256': hashlib.sha256(self.corpus).hexdigest()}
        self.proof = {'schema': 'fdec313-private-preparation/v1', 'phase': 'complete',
                      'inputs': self.state, 'guard_sha256': hashlib.sha256(self.guard).hexdigest(),
                      'corpus_sha256': hashlib.sha256(self.corpus).hexdigest()}

    def data(self):
        return json.dumps(self.proof, sort_keys=True).encode()

    def test_exact_record_and_bytes(self):
        self.assertEqual(private_records.verify_preparation(self.data(), self.guard, self.corpus, self.state, self.guard),
                         hashlib.sha256(self.data()).hexdigest())
        for guard, corpus, state in ((b'changed', self.corpus, self.state),
                                     (self.guard, b'changed', self.state),
                                     (self.guard, self.corpus, dict(self.state, q5={})),
                                     (self.guard, self.corpus, None)):
            with self.assertRaises(ValueError):
                private_records.verify_preparation(self.data(), guard, corpus, state, self.guard)

        changed_guard = b'substituted guard'
        self.proof['guard_sha256'] = hashlib.sha256(changed_guard).hexdigest()
        with self.assertRaises(ValueError):
            private_records.verify_preparation(self.data(), changed_guard, self.corpus, self.state, self.guard)

    def test_invalid_or_duplicate_record_is_rejected(self):
        for raw in (b'{"schema":"a","schema":"b"}', b'{}', b'null'):
            with self.assertRaises(ValueError):
                private_records.verify_preparation(raw, self.guard, self.corpus, self.state, self.guard)
        self.proof['phase'] = 'partial'
        with self.assertRaises(ValueError):
            private_records.verify_preparation(self.data(), self.guard, self.corpus, self.state, self.guard)

    def test_receipt_binds_live_identity_and_prepared_files(self):
        unit, pid, nonce, manifest, invocation = 'fdec313-private-prepare-v1', 42, 'a' * 64, 'b' * 64, 'c' * 32
        receipt = {'schema': 'fdec313-private-stage-completion/v1', 'phase': 'complete', 'unit': unit,
                   'pid': pid, 'nonce': nonce, 'manifest': manifest, 'invocation': invocation,
                   'preparation_sha256': hashlib.sha256(self.data()).hexdigest()}
        encode = lambda value: json.dumps(value, sort_keys=True).encode()
        validate = lambda data, proof=self.data(), guard=self.guard, corpus=self.corpus: private_records.verify_receipt(
            data, proof, guard, corpus, unit, pid, nonce, manifest, invocation)
        self.assertEqual(validate(encode(receipt))['preparation_sha256'], receipt['preparation_sha256'])
        for field in receipt:
            changed = dict(receipt, **{field: 'invalid'})
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate(encode(changed))
        with self.assertRaises(ValueError):
            validate(encode(receipt), guard=b'changed')
        with self.assertRaises(ValueError):
            validate(encode(receipt), proof=self.data() + b' ')


if __name__ == '__main__':
    unittest.main()
