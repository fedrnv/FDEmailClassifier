"""Synthetic signatures generated independently with OpenSSL and the RFC 8032 test key."""
import hashlib
import json
import threading
import unittest

import fdemailclassifier as fdec

PUBLIC = bytes.fromhex('d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a')
OTHER = bytes.fromhex('3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c')
INSTALLATION = 'd' * 64
GRANT = 'a' * 64
VECTORS = {
    'r4': (4, 120, 180, [], '803b555f5f782b7b73ec88308c663cd1ebac79af0c1244aa5e32b39e7d07bcee317d5e846a057fe93e90f3fcaa7b9208d28c970cd8fdaad8c00d77dc06c00e0a'),
    'r5': (5, 120, 180, [], '30864e4f5f803f0b726fb8a3c48b41be38030041ca2f0d5483db7552e256c619515ddad91b2c02c985981825549727863eccfaf4abb5f6eeb8917c7f607cd40c'),
    'r5_revoked': (5, 120, 180, [GRANT], '21aa6b9bf39cf5b77bb5b8f39b1c94afbb68f2ace88217fc570963411f633ff7351ec99cee80b9299ebcbda42cae45c05693735162095f0084a8397611cc9202'),
    'r6_expired': (6, 70, 130, [], 'e04ad3835125b8914195ba91db3ba09bd43cf276d3cdabc8c755bdfcd39fcc232bfdbf17e4f85335272d083e70305c0bd96ad6d26106f22ecb705564d362bd0b'),
    'r7_future': (7, 160, 190, [GRANT], 'f3c7a6c7c11df46c40608a0580159c7b25bb3fc9733e6ef0d5ccb1530d8e157bc41c4608b07ad7688d5727fa73429d0339ab5533added1a79e271bc8bc4ee207'),
}


def vector(name):
    revision, issued, expires, revoked, signature = VECTORS[name]
    value = {'schema': 'fdec-private-use-status/v1', 'installation_sha256': INSTALLATION,
             'revision': revision, 'issued_at': issued, 'expires_at': expires,
             'revoked_grants': revoked}
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii'), bytes.fromhex(signature)


class StatusBindingTests(unittest.TestCase):
    def test_authentication_observation_conflict_and_recovery(self):
        observer = fdec.StatusObserver(PUBLIC, INSTALLATION)
        self.assertIsNone(observer.snapshot(GRANT))
        data, signature = vector('r5')
        observer.observe(data, signature)
        self.assertEqual(observer.snapshot(GRANT), (5, hashlib.sha256(data).hexdigest(), False))
        observer.observe(data, signature)
        with self.assertRaises(fdec.StatusObservationError):
            observer.observe(*vector('r4'))
        self.assertEqual(observer.snapshot(GRANT)[0], 5)
        with self.assertRaises(fdec.StatusObservationError):
            observer.observe(*vector('r5_revoked'))
        self.assertIsNone(observer.snapshot(GRANT))
        with self.assertRaises(fdec.StatusObservationError):
            observer.observe(data, signature)
        self.assertIsNone(observer.snapshot(GRANT))
        expired, sig = vector('r6_expired')
        observer.observe(expired, sig)
        self.assertEqual(observer.snapshot(GRANT), (6, hashlib.sha256(expired).hexdigest(), False))
        future, sig = vector('r7_future')
        observer.observe(future, sig)
        self.assertEqual(observer.snapshot(GRANT), (7, hashlib.sha256(future).hexdigest(), True))

    def test_wrong_inputs_and_signature_leave_state_and_hide_values(self):
        data, signature = vector('r5')
        observer = fdec.StatusObserver(PUBLIC, INSTALLATION)
        observer.observe(data, signature)
        for candidate, signed in [(data + b'private-sentinel', signature),
                                  (data, bytes(64)), (b'private-sentinel', signature),
                                  (b' ' * (96 * 1024 + 1), signature)]:
            with self.assertRaises(fdec.StatusAuthenticationError) as caught:
                observer.observe(candidate, signed)
            self.assertNotIn('private-sentinel', str(caught.exception))
            self.assertIsNone(caught.exception.__context__)
            self.assertEqual(observer.snapshot(GRANT)[0], 5)
        for other in (fdec.StatusObserver(OTHER, INSTALLATION), fdec.StatusObserver(PUBLIC, 'c' * 64)):
            with self.assertRaises(fdec.StatusAuthenticationError):
                other.observe(data, signature)
            self.assertIsNone(other.snapshot(GRANT))
        for call in (lambda: fdec.StatusObserver(b'private-sentinel', INSTALLATION),
                     lambda: fdec.StatusObserver(PUBLIC, '\ud800private-sentinel'),
                     lambda: observer.observe(bytearray(data), signature),
                     lambda: observer.observe(data, b'private-sentinel'),
                     lambda: observer.snapshot('\ud800private-sentinel')):
            with self.assertRaises(fdec.InvalidInputError) as caught:
                call()
            self.assertNotIn('private-sentinel', str(caught.exception))
            self.assertIsNone(caught.exception.__context__)

    def test_concurrent_observations_cannot_roll_back(self):
        observer = fdec.StatusObserver(PUBLIC, INSTALLATION)
        barrier = threading.Barrier(3)
        errors = []
        def submit(name):
            try:
                barrier.wait(timeout=2)
                observer.observe(*vector(name))
            except BaseException as error:
                errors.append((name, error))
        workers = [threading.Thread(target=submit, args=(name,)) for name in ('r4', 'r5')]
        for worker in workers:
            worker.start()
        barrier.wait(timeout=2)
        for worker in workers:
            worker.join(2)
            self.assertFalse(worker.is_alive())
        self.assertTrue(all(name == 'r4' and isinstance(error, fdec.StatusObservationError)
                            for name, error in errors))
        data, _ = vector('r5')
        self.assertEqual(observer.snapshot(GRANT), (5, hashlib.sha256(data).hexdigest(), False))

    def test_concurrent_equivocation_holds_conflict(self):
        observer = fdec.StatusObserver(PUBLIC, INSTALLATION)
        barrier = threading.Barrier(3)
        errors = []
        def submit(name):
            try:
                barrier.wait(timeout=2)
                observer.observe(*vector(name))
            except BaseException as error:
                errors.append(error)
        workers = [threading.Thread(target=submit, args=(name,)) for name in ('r5', 'r5_revoked')]
        for worker in workers:
            worker.start()
        barrier.wait(timeout=2)
        for worker in workers:
            worker.join(2)
            self.assertFalse(worker.is_alive())
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], fdec.StatusObservationError)
        self.assertIsNone(observer.snapshot(GRANT))


if __name__ == '__main__':
    unittest.main()
