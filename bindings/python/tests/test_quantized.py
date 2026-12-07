"""Synthetic Python boundary checks; no trained model or mailbox is used."""
import json
import os
from pathlib import Path
import select
import signal
import shutil
import subprocess
import tempfile
import unittest

import fdemailclassifier as fdec
from fdemailclassifier import _native
from test_candidate import fixture, hexdigest


def signed_synthetic_shared(root, technical=None):
    """Use the public RFC 8032 example key only for synthetic local fixtures."""
    manifest, description, signed, ids = fixture(root)
    document = json.loads(manifest)

    def put(data):
        digest = hexdigest(data)
        (root / f'{digest}.gguf').write_bytes(data)
        return {'sha256': digest, 'size': len(data)}

    first = put(Path(technical[1]).read_bytes() if technical else b'synthetic adapter A')
    second = put(Path(technical[2]).read_bytes() if technical else b'synthetic adapter B longer')
    derivative = put(Path(technical[0]).read_bytes() if technical else b'synthetic quantized base')
    document['files'].extend([
        {'path': 'providers/833_step650/adapter-f16.gguf', **first},
        {'path': 'providers/1234_step960/adapter-f16.gguf', **second},
    ])
    encode = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')
    manifest = encode(document)
    lineage = encode({'schema': 'fdec-quantized-shared-lineage/v1',
                      'original_manifest_sha256': hexdigest(manifest),
                      'original_base': {'sha256': ids['base'], 'size': 2},
                      'derivative': derivative, 'format': 'Q5_K_M',
                      'adapter_833': first, 'adapter_1234': second})
    # DER prefix and seed are the public RFC 8032 test vector, never a project key.
    key = root / 'rfc8032-test-key.der'
    key.write_bytes(bytes.fromhex('302e020100300506032b657004220420'
                                  '9d61b19deffd5a60ba844af492ec2cc4'
                                  '4449c5697b326919703bac031cae7f60'))
    message = root / 'synthetic-signing-input'

    def use_for(manifest_bytes, grant_id):
        value = dict(signed)
        grant = json.loads(value['grant'])
        grant['manifest_sha256'] = hexdigest(manifest_bytes)
        grant['grant_id'] = grant_id * 64
        value['grant'] = encode(grant)
        value['manifest_sha256'] = hexdigest(manifest_bytes)
        message.write_bytes(b'fdec-private-use-grant/v2\0' + value['grant'])
        value['grant_signature'] = subprocess.run(
            ['openssl', 'pkeyutl', '-sign', '-rawin', '-keyform', 'DER', '-inkey', str(key),
             '-in', str(message)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
        return value

    return manifest, description, use_for(manifest, 'a'), use_for(lineage, 'b'), lineage


class WrapperTests(unittest.TestCase):
    def test_request_result_update_and_close(self):
        value = {'schema_version': '1', 'status': 'unknown', 'topics': [], 'priority': 'unknown',
                 'security': {'spam': 'unknown', 'phishing': 'unknown', 'malware': 'unknown'},
                 'suggested_action': 'review'}

        class Result:
            def classification(self):
                return json.dumps(value)
            def recheck(self, worker):
                self.worker = worker

        class Request:
            def __init__(self):
                self.cancelled = False
                self.bound = Result()
            def result(self):
                return self.bound
            def cancel(self):
                self.cancelled = True

        class Session:
            def __init__(self):
                self.request = Request()
                self.closed = False
            def update_uses(self, first, second):
                self.uses = (first, second)
            def submit(self, subject, body, **kwargs):
                self.call = (subject, body, kwargs)
                return self.request
            def close(self):
                self.closed = True

        class Candidate:
            def __init__(self):
                self.session = Session()
            def start(self, **kwargs):
                self.options = kwargs
                return self.session

        candidate = Candidate()
        classifier = fdec.QuantizedClassifier.from_candidate(candidate, adaptive=False, threads=1)
        self.assertFalse(candidate.options['adaptive'])
        self.assertEqual(candidate.options['threads'], 1)
        classifier.update_uses({'synthetic': 1}, {'synthetic': 2})
        self.assertEqual(candidate.session.uses, ({'synthetic': 1}, {'synthetic': 2}))
        request = classifier.submit('synthetic subject', 'synthetic body')
        request.cancel()
        self.assertTrue(candidate.session.request.cancelled)
        result = request.result()
        self.assertEqual(result.classification(), value)
        result.recheck(classifier)
        self.assertIs(candidate.session.request.bound.worker, candidate.session)
        classifier.close()
        self.assertTrue(candidate.session.closed)
        with self.assertRaises(fdec.ClassificationError):
            classifier.submit('synthetic subject', 'synthetic body')
        with self.assertRaises(fdec.ClassificationError):
            result.recheck(classifier)

    def test_context_limit_error_is_distinct(self):
        self.assertTrue(issubclass(fdec.NativeContextLimitError, fdec.ClassificationError))

    @unittest.skipIf(hasattr(_native, 'prepare_quantized_candidate'), 'feature is enabled')
    def test_unavailable_build_fails_closed(self):
        with self.assertRaises(fdec.ModelUnavailableError):
            fdec.prepare_quantized_candidate('/synthetic', 1, 1, b'{}', 'a' * 64,
                                             b'{}', 'und', {}, {}, b'{}')


@unittest.skipUnless(hasattr(_native, 'prepare_quantized_candidate'), 'requires Linux shared feature')
class NativeInputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='fdec032-quantized-input-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest, self.description, self.signed, _ = fixture(self.root)

    def prepare(self, **kwargs):
        return fdec.prepare_quantized_candidate(
            str(self.root), 65536, 196608, self.manifest, hexdigest(self.manifest),
            self.description, 'und', self.signed, self.signed, b'{}', **kwargs)

    def test_all_role_subsets_reach_lineage_validation_and_release_permit(self):
        roles = ('provider_833', 'provider_1234', 'base_encoder')
        for mask in range(1, 8):
            selected = tuple(role for index, role in enumerate(roles) if mask & (1 << index))
            with self.subTest(selected=selected), self.assertRaises(fdec.ModelUnavailableError):
                self.prepare(model_roles=selected)

    def test_malformed_profiles_and_inputs_fail_without_echo(self):
        for roles in ((), ('unknown',), ('provider_833', 'provider_833'), ['provider_833'], True):
            with self.subTest(roles=roles), self.assertRaises(fdec.InvalidInputError):
                self.prepare(model_roles=roles)
        marker = 'SYNTHETIC_PRIVATE_SENTINEL'
        with self.assertRaises(fdec.InvalidInputError) as caught:
            fdec.prepare_quantized_candidate(marker, True, 1, b'{}', 'a' * 64, b'{}',
                                             'und', {}, {}, b'{}')
        self.assertNotIn(marker, str(caught.exception))
        for name in ('QuantizedCandidate', 'QuantizedSession', 'QuantizedRequest', 'QuantizedResult'):
            with self.subTest(name=name), self.assertRaises(TypeError):
                getattr(_native, name)()

    @unittest.skipUnless(shutil.which('openssl'), 'requires OpenSSL for public synthetic signatures')
    def test_prepared_candidate_validates_before_consumption(self):
        manifest, description, original, derivative, lineage = signed_synthetic_shared(self.root)
        candidate = fdec.prepare_quantized_candidate(
            str(self.root), 65536, 196608, manifest, hexdigest(manifest), description,
            'und', original, derivative, lineage, model_roles=('base_encoder',))

        class IntSubclass(int):
            pass

        for kwargs in ({'threads': True}, {'threads': IntSubclass(1)}, {'threads': -1},
                       {'threads': 17}, {'adaptive': 1}, {'queue_capacity': True},
                       {'context_tokens': 8193}, {'context_tokens': 2048, 'retry_context_tokens': 1280}):
            with self.subTest(kwargs=kwargs), self.assertRaises(fdec.InvalidInputError):
                candidate.start(**kwargs)
        # The deliberately invalid random bytes cannot open as a native model.
        # Reaching this error also proves invalid arguments did not consume the candidate.
        with self.assertRaises((fdec.ModelUnavailableError, fdec.ClassificationError)):
            candidate.start(adaptive=False)

    @unittest.skipUnless(shutil.which('openssl') and all(os.environ.get(key) for key in (
        'FDEC_TEST_Q5K_1024', 'FDEC_TEST_LORA_833_1024', 'FDEC_TEST_LORA_1234_1024')),
        'requires random technical Q5 and synthetic adapter fixtures')
    def test_technical_security_profile_starts_and_classifies(self):
        technical = [os.environ[key] for key in (
            'FDEC_TEST_Q5K_1024', 'FDEC_TEST_LORA_833_1024', 'FDEC_TEST_LORA_1234_1024')]
        manifest, description, original, derivative, lineage = signed_synthetic_shared(self.root, technical)
        candidate = fdec.prepare_quantized_candidate(
            str(self.root), 256 * 1024 * 1024, 512 * 1024 * 1024, manifest, hexdigest(manifest),
            description, 'und', original, derivative, lineage, model_roles=('base_encoder',))
        with fdec.QuantizedClassifier.from_candidate(candidate, startup_timeout_seconds=120,
                                                    request_timeout_seconds=120) as classifier:
            class IntSubclass(int):
                pass
            for kwargs in ({'attempts': True}, {'attempts': IntSubclass(1)}, {'attempts': -1},
                           {'attempts': 256}, {'html': 1}):
                with self.subTest(kwargs=kwargs), self.assertRaises(fdec.InvalidInputError):
                    classifier.submit('synthetic subject', 'synthetic body', **kwargs)
            result = classifier.submit('synthetic subject', 'synthetic body').result()
            classification = result.classification()
            self.assertEqual(classification['schema_version'], '1')
            result.recheck(classifier)
            classifier.update_uses(original, derivative)
            stale_original = dict(original, now_utc_seconds=149)
            stale_derivative = dict(derivative, now_utc_seconds=149)
            with self.assertRaises(fdec.ModelUnavailableError):
                classifier.update_uses(stale_original, stale_derivative)
            with self.assertRaises(fdec.ClassificationError):
                classifier.submit('synthetic subject', 'synthetic body').result()
            classifier.update_uses(original, derivative)
            self.assertEqual(classifier.submit('synthetic subject', 'synthetic body').result()
                             .classification()['schema_version'], '1')

    @unittest.skipUnless(shutil.which('openssl') and all(os.environ.get(key) for key in (
        'FDEC_TEST_Q5K_1024', 'FDEC_TEST_LORA_833_1024', 'FDEC_TEST_LORA_1234_1024',
        'FDEC_TEST_PROFILE_MASK')), 'requires a random technical model and a profile mask')
    def test_technical_profile_starts(self):
        technical = [os.environ[key] for key in (
            'FDEC_TEST_Q5K_1024', 'FDEC_TEST_LORA_833_1024', 'FDEC_TEST_LORA_1234_1024')]
        mask = int(os.environ['FDEC_TEST_PROFILE_MASK'])
        self.assertIn(mask, range(1, 8))
        roles = ('provider_833', 'provider_1234', 'base_encoder')
        selected = tuple(role for index, role in enumerate(roles) if mask & (1 << index))
        manifest, description, original, derivative, lineage = signed_synthetic_shared(self.root, technical)
        candidate = fdec.prepare_quantized_candidate(
            str(self.root), 256 * 1024 * 1024, 512 * 1024 * 1024, manifest, hexdigest(manifest),
            description, 'und', original, derivative, lineage, model_roles=selected)
        with fdec.QuantizedClassifier.from_candidate(candidate, adaptive=mask % 2 == 0,
                                                    startup_timeout_seconds=120,
                                                    request_timeout_seconds=120) as classifier:
            classifier.update_uses(original, derivative)

    @unittest.skipUnless(hasattr(os, 'fork') and shutil.which('openssl') and all(os.environ.get(key) for key in (
        'FDEC_TEST_Q5K_1024', 'FDEC_TEST_LORA_833_1024', 'FDEC_TEST_LORA_1234_1024')),
        'requires Linux, a random technical model and synthetic adapters')
    def test_technical_session_rejects_inherited_use_after_fork(self):
        technical = [os.environ[key] for key in (
            'FDEC_TEST_Q5K_1024', 'FDEC_TEST_LORA_833_1024', 'FDEC_TEST_LORA_1234_1024')]
        manifest, description, original, derivative, lineage = signed_synthetic_shared(self.root, technical)
        candidate = fdec.prepare_quantized_candidate(
            str(self.root), 256 * 1024 * 1024, 512 * 1024 * 1024, manifest, hexdigest(manifest),
            description, 'und', original, derivative, lineage, model_roles=('base_encoder',))
        with fdec.QuantizedClassifier.from_candidate(candidate, startup_timeout_seconds=120,
                                                    request_timeout_seconds=120) as classifier:
            read_fd, write_fd = os.pipe()
            child = os.fork()
            if child == 0:
                os.close(read_fd)
                try:
                    classifier.submit('synthetic subject', 'synthetic body')
                except fdec.ModelUnavailableError:
                    os.write(write_fd, b'rejected')
                finally:
                    os.close(write_fd)
                    os._exit(0)
            os.close(write_fd)
            try:
                ready, _, _ = select.select([read_fd], [], [], 5)
                if not ready:
                    os.kill(child, signal.SIGKILL)
                    self.fail('forked child did not reject promptly')
                self.assertEqual(os.read(read_fd, 32), b'rejected')
            finally:
                os.close(read_fd)
                os.waitpid(child, 0)
            self.assertEqual(classifier.submit('synthetic subject', 'synthetic body').result()
                             .classification()['schema_version'], '1')


if __name__ == '__main__':
    unittest.main()
