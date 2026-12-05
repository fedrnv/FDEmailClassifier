"""Host-controlled worker ownership using only synthetic inputs and public keys."""
import gc
import hashlib
import os
from pathlib import Path
import sys
import threading
import time
import unittest

import fdemailclassifier as fdec
from test_candidate import fixture, hexdigest


class HostRuntimeTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory(prefix='fdec032-host-runtime-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest, self.description, self.signed, _ = fixture(self.root)

    def candidate(self):
        return fdec.prepare_candidate(str(self.root), 65536, 196608, self.manifest,
                                      hexdigest(self.manifest), self.description, 'und', self.signed)

    def bundle(self, candidate):
        kwargs = {'staging_dir': str(self.root)} if os.name == 'nt' else {}
        return candidate.prepare_native(self.signed, **kwargs)

    def test_argument_and_observation_errors_do_not_consume(self):
        candidate = self.candidate()
        baseline = candidate.snapshot_budget()[0]
        bundle = self.bundle(candidate)
        class TupleSubclass(tuple):
            def __iter__(self):
                raise AssertionError('untrusted tuple conversion')
        class StringSubclass(str):
            def __str__(self):
                raise AssertionError('untrusted string conversion')
        for options in ({'threads': True}, {'threads': 0}, {'context_tokens': 8193},
                        {'queue_capacity': 0}, {'request_timeout_seconds': 0},
                        {'startup_timeout_seconds': 0}, {'startup_timeout_seconds': True},
                        {'startup_timeout_seconds': 301}, {'model_roles': ()},
                        {'model_roles': ['provider_833']}, {'model_roles': ('unknown',)},
                        {'model_roles': ('provider_833', 'provider_833')},
                        {'model_roles': (True,)}, {'model_roles': TupleSubclass(('provider_833',))},
                        {'model_roles': (StringSubclass('provider_833'),)}):
            with self.subTest(options=options), self.assertRaises(fdec.InvalidInputError):
                bundle.start_host_controlled(self.signed, **options)
        with self.assertRaises(fdec.InvalidInputError):
            bundle.start_host_controlled(dict(self.signed, grant=b''))
        observation = bundle.recheck(self.signed)
        for seconds in (61, 300):
            with self.subTest(startup_timeout_seconds=seconds), self.assertRaises(fdec.BusyError):
                bundle.start_host_controlled(self.signed, startup_timeout_seconds=seconds)
        with self.assertRaises(fdec.BusyError):
            bundle.start_host_controlled(self.signed)
        self.assertEqual(observation.grant_id, 'a' * 64)
        del observation
        gc.collect()
        bad = dict(self.signed, status_signature=bytes(64))
        with self.assertRaises(fdec.ModelUnavailableError):
            bundle.start_host_controlled(bad)
        with self.assertRaises(fdec.ModelUnavailableError):
            bundle.recheck(self.signed)
        with self.assertRaises(fdec.ModelUnavailableError):
            bundle.start_host_controlled(self.signed)
        self.assertEqual(candidate.snapshot_budget()[0], baseline)

    def test_failed_backend_consume_is_atomic_between_threads(self):
        candidate = self.candidate()
        baseline = candidate.snapshot_budget()[0]
        bundle = self.bundle(candidate)  # intentionally non-GGUF fake bytes
        barrier = threading.Barrier(3)
        outcomes = []
        def start():
            barrier.wait(timeout=5)
            try:
                outcomes.append(bundle.start_host_controlled(self.signed))
            except BaseException as exc:
                outcomes.append(exc)
        workers = [threading.Thread(target=start) for _ in range(2)]
        for worker in workers:
            worker.start()
        barrier.wait(timeout=5)
        for worker in workers:
            worker.join(30)
            self.assertFalse(worker.is_alive())
        self.assertEqual(len(outcomes), 2)
        self.assertTrue(all(isinstance(value, (fdec.ModelUnavailableError, fdec.BusyError)) for value in outcomes))
        with self.assertRaises(fdec.ModelUnavailableError):
            bundle.recheck(self.signed)
        self.assertEqual(candidate.snapshot_budget()[0], baseline)

    def test_recheck_racing_start_retains_or_consumes_without_losing_bundle(self):
        candidate = self.candidate()
        baseline = candidate.snapshot_budget()[0]
        bundle = self.bundle(candidate)
        barrier = threading.Barrier(3)
        results = {}
        def recheck():
            barrier.wait(timeout=5)
            try:
                results['observation'] = bundle.recheck(self.signed)
            except BaseException as exc:
                results['observation'] = exc
        def start():
            barrier.wait(timeout=5)
            try:
                results['start'] = bundle.start_host_controlled(
                    dict(self.signed, status_signature=bytes(64)))
            except BaseException as exc:
                results['start'] = exc
        workers = [threading.Thread(target=recheck), threading.Thread(target=start)]
        for worker in workers:
            worker.start()
        barrier.wait(timeout=5)
        for worker in workers:
            worker.join(30)
            self.assertFalse(worker.is_alive())
        if type(results['observation']) is fdec.PreliminaryUseObservation:
            self.assertIsInstance(results['start'], fdec.BusyError)
            self.assertEqual(results['observation'].grant_id, 'a' * 64)
            results.clear()
            gc.collect()
            with self.assertRaises(fdec.ModelUnavailableError):
                bundle.start_host_controlled(dict(self.signed, status_signature=bytes(64)))
        else:
            self.assertIsInstance(results['observation'], fdec.ModelUnavailableError)
            self.assertIsInstance(results['start'], fdec.ModelUnavailableError)
            results.clear()
            gc.collect()
        with self.assertRaises(fdec.ModelUnavailableError):
            bundle.recheck(self.signed)
        self.assertEqual(candidate.snapshot_budget()[0], baseline)

    def test_high_level_factory_propagates_unavailable(self):
        candidate = self.candidate()
        bundle = self.bundle(candidate)
        with self.assertRaises(fdec.ModelUnavailableError):
            fdec.Classifier.from_host_bundle(bundle, dict(self.signed, status_signature=bytes(64)))

    def test_high_level_factory_forwards_model_roles(self):
        calls = []
        class Handle:
            def close(self):
                calls.append('closed')
        class Bundle:
            def start_host_controlled(self, signed, **kwargs):
                calls.append((signed, kwargs))
                return Handle()
        roles = ('provider_833', 'base_encoder')
        instance = fdec.Classifier.from_host_bundle(Bundle(), self.signed, model_roles=roles)
        self.assertEqual(calls[0][1]['model_roles'], roles)
        instance.close()
        self.assertEqual(calls[1], 'closed')


@unittest.skipUnless(os.environ.get('FDEC_TEST_HOST_NATIVE_FIXTURE'), 'requires random technical GGUF and CPU wheel')
class HostCpuFixtureTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'linux' and sys.maxsize > 2**32,
                         'profiled native fixture requires 64-bit Linux')
    def test_profiled_candidates_start_matching_cpu_profiles(self):
        root = Path(os.environ['FDEC_TEST_HOST_NATIVE_FIXTURE'])
        read = lambda name: (root / name).read_bytes()
        manifest, description = read('manifest.bin'), read('description.bin')
        digest = lambda data: hashlib.sha256(data).hexdigest()
        signed = {'issuer_public_key': read('issuer.bin'), 'grant': read('grant-a.bin'),
                  'grant_signature': read('grant-a.sig'), 'status': read('status-5.bin'),
                  'status_signature': read('status-5.sig'), 'manifest_sha256': digest(manifest),
                  'description_sha256': digest(description), 'installation_sha256': 'd' * 64,
                  'status_sha256': digest(read('status-5.bin')), 'minimum_status_revision': 5,
                  'now_utc_seconds': 150, 'maximum_status_age_seconds': 60,
                  'maximum_grant_lifetime_seconds': 100}
        args = (str(root), 15_677_536, 15_676_512 * 8,
                manifest, digest(manifest), description, 'und', signed)
        names = ('provider_833', 'provider_1234', 'base_encoder')
        def prepare(**options):
            deadline = time.monotonic() + 30
            while True:
                try:
                    return fdec.prepare_candidate(*args, **options)
                except fdec.BusyError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.02)
        for shared in (False, True):
            full = prepare(shared_model_snapshots=shared)
            full_bytes = full.snapshot_budget()[0]
            del full
            gc.collect()
            for mask in range(1, 8):
                roles = tuple(name for i, name in enumerate(names) if mask & (1 << i))
                candidate = prepare(shared_model_snapshots=shared, model_roles=roles)
                used = candidate.snapshot_budget()[0]
                self.assertEqual(used, full_bytes - 15_676_512 * (3 - len(roles)))
                print(f"profile fixture: shared={shared}, roles={len(roles)}, retained_bytes={used}", flush=True)
                bundle = candidate.prepare_native(signed, model_roles=roles)
                self.assertEqual(candidate.snapshot_budget()[0],
                                 used if shared else used + 15_676_512 * len(roles))
                runtime = bundle.start_host_controlled(signed, startup_timeout_seconds=300,
                                                       model_roles=roles)
                runtime.close()
                del runtime, bundle, candidate
                gc.collect()

    @unittest.skipUnless(sys.platform == 'linux' and sys.maxsize > 2**32,
                         'shared model snapshots require 64-bit Linux')
    def test_shared_linux_models_start_all_cpu_profiles(self):
        root = Path(os.environ['FDEC_TEST_HOST_NATIVE_FIXTURE'])
        read = lambda name: (root / name).read_bytes()
        manifest, description = read('manifest.bin'), read('description.bin')
        digest = lambda data: hashlib.sha256(data).hexdigest()
        signed = {'issuer_public_key': read('issuer.bin'), 'grant': read('grant-a.bin'),
                  'grant_signature': read('grant-a.sig'), 'status': read('status-5.bin'),
                  'status_signature': read('status-5.sig'), 'manifest_sha256': digest(manifest),
                  'description_sha256': digest(description), 'installation_sha256': 'd' * 64,
                  'status_sha256': digest(read('status-5.bin')), 'minimum_status_revision': 5,
                  'now_utc_seconds': 150, 'maximum_status_age_seconds': 60,
                  'maximum_grant_lifetime_seconds': 100}
        candidate = fdec.prepare_candidate(str(root), 15_677_536, 15_676_512 * 4,
                                           manifest, digest(manifest), description, 'und', signed,
                                           shared_model_snapshots=True)
        baseline = candidate.snapshot_budget()[0]
        names = ('provider_833', 'provider_1234', 'base_encoder')
        for mask in range(1, 8):
            roles = tuple(name for i, name in enumerate(names) if mask & (1 << i))
            deadline = time.monotonic() + 30
            while True:
                try:
                    bundle = candidate.prepare_native(signed, model_roles=roles)
                    break
                except fdec.BusyError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.02)
            self.assertEqual(candidate.snapshot_budget()[0], baseline)
            runtime = bundle.start_host_controlled(signed, startup_timeout_seconds=300,
                                                   model_roles=roles)
            runtime.close()
            del runtime, bundle
            gc.collect()
        del candidate
        gc.collect()

    def test_real_native_worker_and_quota_lifetime(self):
        root = Path(os.environ['FDEC_TEST_HOST_NATIVE_FIXTURE'])
        read = lambda name: (root / name).read_bytes()
        manifest, description = read('manifest.bin'), read('description.bin')
        digest = lambda data: hashlib.sha256(data).hexdigest()
        signed = {'issuer_public_key': read('issuer.bin'), 'grant': read('grant-a.bin'),
                  'grant_signature': read('grant-a.sig'), 'status': read('status-5.bin'),
                  'status_signature': read('status-5.sig'), 'manifest_sha256': digest(manifest),
                  'description_sha256': digest(description), 'installation_sha256': 'd' * 64,
                  'status_sha256': digest(read('status-5.bin')), 'minimum_status_revision': 5,
                  'now_utc_seconds': 150, 'maximum_status_age_seconds': 60,
                  'maximum_grant_lifetime_seconds': 100}
        def prepare():
            return fdec.prepare_candidate(str(root), 15_677_536, 15_676_512 * 8,
                                          manifest, digest(manifest), description, 'und', signed)
        candidate = prepare()
        kwargs = {'staging_dir': str(root)} if os.name == 'nt' else {}
        bundle = candidate.prepare_native(signed, **kwargs)
        observation = bundle.recheck(signed)
        with self.assertRaises(fdec.BusyError):
            bundle.start_host_controlled(signed)
        del observation
        gc.collect()
        barrier = threading.Barrier(3)
        outcomes = []
        def start():
            barrier.wait(timeout=5)
            try:
                outcomes.append(bundle.start_host_controlled(signed))
            except BaseException as exc:
                outcomes.append(exc)
        workers = [threading.Thread(target=start) for _ in range(2)]
        for worker in workers:
            worker.start()
        barrier.wait(timeout=5)
        for worker in workers:
            worker.join(100)
            self.assertFalse(worker.is_alive())
        sessions = [value for value in outcomes if type(value) is fdec._native.NativeClassifier]
        errors = [value for value in outcomes if isinstance(value, fdec.ModelUnavailableError)]
        self.assertEqual((len(sessions), len(errors)), (1, 1))
        runtime = sessions.pop()
        del errors, sessions, outcomes, workers, bundle, candidate
        gc.collect()
        with self.assertRaises(fdec.BusyError):
            prepare()
        request = runtime.submit_bound('<|im_end|>', 'synthetic')
        with self.assertRaises(fdec.ClassificationError):
            request.wait()
        del request
        runtime.close()
        del runtime
        gc.collect()
        deadline = time.monotonic() + 30
        while True:
            try:
                replacement = prepare()
                break
            except fdec.BusyError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(.02)
        second_bundle = replacement.prepare_native(signed, **kwargs)
        classifier = fdec.Classifier.from_host_bundle(second_bundle, signed, startup_timeout_seconds=300,
                                                     model_roles=('provider_833',))
        self.assertIs(type(classifier._handle), fdec._native.NativeClassifier)
        classifier.close()
        del classifier, second_bundle, replacement
        gc.collect()
        deadline = time.monotonic() + 30
        while True:
            try:
                replacement = prepare()
                break
            except fdec.BusyError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(.02)
        # Exercise the actual Python/native startup for all seven subsets.
        # The technical GGUF is random and does not qualify model quality.
        baseline = replacement.snapshot_budget()[0]
        def prepare_roles(roles):
            deadline = time.monotonic() + 30
            while True:
                try:
                    return replacement.prepare_native(signed, model_roles=roles, **kwargs)
                except fdec.BusyError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.02)
        mismatched = prepare_roles(('provider_833',))
        with self.assertRaises(fdec.ModelUnavailableError):
            mismatched.start_host_controlled(signed, startup_timeout_seconds=300,
                                             model_roles=('provider_833', 'provider_1234'))
        del mismatched
        gc.collect()
        deadline = time.monotonic() + 30
        while replacement.snapshot_budget()[0] != baseline:
            if time.monotonic() >= deadline:
                self.fail('mismatched preparation was not released')
            time.sleep(.02)
        superset = prepare_roles(('provider_833', 'provider_1234'))
        runtime = superset.start_host_controlled(signed, startup_timeout_seconds=300,
                                               model_roles=('provider_833',))
        runtime.close()
        del runtime, superset
        gc.collect()
        deadline = time.monotonic() + 30
        while replacement.snapshot_budget()[0] != baseline:
            if time.monotonic() >= deadline:
                self.fail('superset preparation was not released')
            time.sleep(.02)
        names = ('provider_833', 'provider_1234', 'base_encoder')
        for mask in range(1, 8):
            roles = tuple(name for i, name in enumerate(names) if mask & (1 << i))
            with self.subTest(model_roles=roles):
                bundle = prepare_roles(roles)
                self.assertEqual(replacement.snapshot_budget()[0], baseline + 15_676_512 * len(roles))
                runtime = bundle.start_host_controlled(signed, startup_timeout_seconds=300,
                                                       model_roles=roles)
                runtime.close()
                del runtime, bundle
                gc.collect()
                deadline = time.monotonic() + 30
                while replacement.snapshot_budget()[0] != baseline:
                    if time.monotonic() >= deadline:
                        self.fail('protected snapshots were not released')
                    time.sleep(.02)
        del replacement
        gc.collect()


if __name__ == '__main__':
    unittest.main()
