"""Synthetic protected bundle ownership and authority checks."""
import gc
import json
import os
from pathlib import Path
import pickle
import subprocess
import sys
import tempfile
import threading
import unittest

import fdemailclassifier as fdec
from test_candidate import fixture, hexdigest, encoded, REVOKED_SIGNATURE, OTHER_GRANT_SIGNATURE


class NativeBundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="fdec032-native-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest, self.description, self.signed, self.ids = fixture(self.root)

    def prepare(self, signed=None, *, language="und", max_file=65536, total=196608):
        return fdec.prepare_candidate(str(self.root), max_file, total, self.manifest,
            hexdigest(self.manifest), self.description, language, self.signed if signed is None else signed)

    def prepare_native(self, candidate, signed=None):
        options = {'staging_dir': str(self.root)} if os.name == 'nt' else {}
        return candidate.prepare_native(self.signed if signed is None else signed, **options)

    def test_shared_linux_candidate_mode_and_platform_boundary(self):
        args = (str(self.root), 65536, 196608, self.manifest,
                hexdigest(self.manifest), self.description, 'und', self.signed)
        for invalid in (1, 'true', [], object()):
            with self.subTest(invalid=invalid), self.assertRaises(fdec.InvalidInputError):
                fdec.prepare_candidate(*args, shared_model_snapshots=invalid)
        if sys.platform != 'linux' or sys.maxsize <= 2**32:
            with self.assertRaises(fdec.ModelUnavailableError):
                fdec.prepare_candidate(*args, shared_model_snapshots=True)
            return
        candidate = fdec.prepare_candidate(*args, shared_model_snapshots=True)
        baseline, _ = candidate.snapshot_budget()
        names = ('provider_833', 'provider_1234', 'base_encoder')
        for mask in range(1, 8):
            roles = tuple(name for i, name in enumerate(names) if mask & (1 << i))
            bundle = candidate.prepare_native(self.signed, model_roles=roles)
            self.assertEqual(candidate.snapshot_budget()[0], baseline)
            self.assertEqual(bundle.recheck(self.signed).grant_id, 'a' * 64)
            del bundle
            gc.collect()
            self.assertEqual(candidate.snapshot_budget()[0], baseline)
        del candidate
        gc.collect()

    def test_native_bundle_retains_candidate_and_status_observation(self):
        candidate = self.prepare()
        baseline, _ = candidate.snapshot_budget()
        bundle = self.prepare_native(candidate)
        self.assertIs(type(bundle), fdec.PreliminaryNativeBundle)
        self.assertEqual(candidate.snapshot_budget()[0], baseline + 6)
        with self.assertRaises(fdec.BusyError):
            self.prepare_native(candidate)
        observation = bundle.recheck(self.signed)
        self.assertEqual(observation.grant_id, 'a' * 64)
        self.assertEqual(observation.status_revision, 5)
        for value in (bundle, observation):
            with self.assertRaises((TypeError, pickle.PicklingError)):
                pickle.dumps(value)
        del value
        with self.assertRaises(TypeError):
            fdec.PreliminaryNativeBundle()
        self.assertFalse(hasattr(bundle, 'path'))
        self.assertFalse(hasattr(bundle, 'classify'))
        del candidate, bundle
        gc.collect()
        with self.assertRaises(fdec.BusyError):
            self.prepare()
        self.assertEqual(observation.grant_id, 'a' * 64)
        del observation
        gc.collect()
        replacement = self.prepare()
        del replacement
        gc.collect()

    def test_profiled_native_preparation_retains_only_selected_copies(self):
        candidate = self.prepare()
        baseline, _ = candidate.snapshot_budget()
        options = {'staging_dir': str(self.root)} if os.name == 'nt' else {}
        for invalid in ((), ['provider_833'], ('unknown',),
                        ('provider_833', 'provider_833'), (True,)):
            with self.subTest(invalid=invalid), self.assertRaises(fdec.InvalidInputError):
                candidate.prepare_native(self.signed, model_roles=invalid, **options)
            self.assertEqual(candidate.snapshot_budget()[0], baseline)
        names = ('provider_833', 'provider_1234', 'base_encoder')
        for mask in range(1, 8):
            roles = tuple(name for i, name in enumerate(names) if mask & (1 << i))
            with self.subTest(model_roles=roles):
                bundle = candidate.prepare_native(self.signed, model_roles=roles, **options)
                self.assertEqual(candidate.snapshot_budget()[0], baseline + 2 * len(roles))
                self.assertEqual(bundle.recheck(self.signed).grant_id, 'a' * 64)
                with self.assertRaises(fdec.BusyError):
                    candidate.prepare_native(self.signed, model_roles=roles, **options)
                del bundle
                gc.collect()
                self.assertEqual(candidate.snapshot_budget()[0], baseline)
        # Default preparation remains the full profile after partial profiles.
        bundle = candidate.prepare_native(self.signed, **options)
        self.assertEqual(candidate.snapshot_budget()[0], baseline + 6)
        del bundle, candidate
        gc.collect()

    def test_candidate_profiles_retain_only_selected_models_and_cannot_expand(self):
        args = (str(self.root), 65536, 196608, self.manifest,
                hexdigest(self.manifest), self.description, 'und', self.signed)
        for invalid in ((), ['provider_833'], ('unknown',),
                        ('provider_833', 'provider_833'), (True,)):
            with self.subTest(invalid=invalid), self.assertRaises(fdec.InvalidInputError):
                fdec.prepare_candidate(*args, model_roles=invalid)
        full = fdec.prepare_candidate(*args)
        full_bytes, _ = full.snapshot_budget()
        del full
        gc.collect()
        names = ('provider_833', 'provider_1234', 'base_encoder')
        modes = (False, True) if sys.platform == 'linux' and sys.maxsize > 2**32 else (False,)
        for shared in modes:
            for mask in range(1, 8):
                roles = tuple(name for i, name in enumerate(names) if mask & (1 << i))
                with self.subTest(shared=shared, roles=roles):
                    candidate = fdec.prepare_candidate(*args, model_roles=roles,
                                                       shared_model_snapshots=shared)
                    used, _ = candidate.snapshot_budget()
                    self.assertEqual(used, full_bytes - 2 * (3 - len(roles)))
                    self.assertEqual(candidate.observe_use(self.signed).grant_id, 'a' * 64)
                    options = {'staging_dir': str(self.root)} if os.name == 'nt' else {}
                    for requested in range(1, 8):
                        selected = tuple(name for i, name in enumerate(names) if requested & (1 << i))
                        if requested & ~mask:
                            with self.assertRaises(fdec.ModelUnavailableError):
                                candidate.prepare_native(self.signed, model_roles=selected, **options)
                        else:
                            bundle = candidate.prepare_native(self.signed, model_roles=selected, **options)
                            self.assertEqual(bundle.recheck(self.signed).grant_id, 'a' * 64)
                            self.assertEqual(candidate.snapshot_budget()[0],
                                             used if shared else used + 2 * len(selected))
                            del bundle
                            gc.collect()
                        self.assertEqual(candidate.snapshot_budget()[0], used)
                    del candidate
                    gc.collect()

    def test_omitted_model_is_checked_at_preparation_and_cannot_be_staged(self):
        args = (str(self.root), 65536, 196608, self.manifest,
                hexdigest(self.manifest), self.description, 'und', self.signed)
        roles = ('provider_833',)
        omitted = self.root / (self.ids['provider_1234'] + '.gguf')
        original = omitted.read_bytes()
        omitted.write_bytes(b'xx')
        with self.assertRaises(fdec.ModelUnavailableError):
            fdec.prepare_candidate(*args, model_roles=roles)
        omitted.write_bytes(original)
        candidate = fdec.prepare_candidate(*args, model_roles=roles)
        omitted.write_bytes(b'xx')
        self.assertEqual(candidate.observe_use(self.signed).grant_id, 'a' * 64)
        options = {'staging_dir': str(self.root)} if os.name == 'nt' else {}
        with self.assertRaises(fdec.ModelUnavailableError):
            candidate.prepare_native(self.signed, model_roles=('provider_1234',), **options)
        bundle = candidate.prepare_native(self.signed, model_roles=roles, **options)
        del bundle, candidate
        gc.collect()
        omitted.write_bytes(original)

    def test_native_bundle_rejects_bad_authority_and_partial_budget(self):
        candidate = self.prepare()
        baseline, _ = candidate.snapshot_budget()
        if os.name == 'nt':
            for path in (None, 'relative', '\\\\server\\share', 'x\x00sentinel'):
                with self.assertRaises(fdec.InvalidInputError) as caught:
                    candidate.prepare_native(self.signed, staging_dir=path)
                self.assertNotIn('sentinel', str(caught.exception))
        else:
            with self.assertRaises(fdec.InvalidInputError):
                candidate.prepare_native(self.signed, staging_dir=str(self.root))
        with self.assertRaises(fdec.ModelUnavailableError):
            self.prepare_native(candidate, dict(self.signed, status_signature=bytes(64)))
        self.assertEqual(candidate.snapshot_budget()[0], baseline)
        bundle = self.prepare_native(candidate)
        revoked = dict(self.signed)
        status = json.loads(revoked['status'])
        status['revoked_grants'] = ['a' * 64]
        revoked['status'] = encoded(status)
        revoked['status_sha256'] = hexdigest(revoked['status'])
        revoked['status_signature'] = REVOKED_SIGNATURE
        other = dict(revoked)
        grant = json.loads(other['grant'])
        grant['grant_id'] = 'b' * 64
        other['grant'] = encoded(grant)
        other['grant_signature'] = OTHER_GRANT_SIGNATURE
        for bad in (revoked, dict(self.signed, now_utc_seconds=180),
                    dict(self.signed, status_signature=bytes(64)), other):
            with self.assertRaises(fdec.ModelUnavailableError):
                bundle.recheck(bad)
        self.assertEqual(bundle.recheck(self.signed).grant_id, 'a' * 64)
        del bundle, candidate
        gc.collect()
        other_candidate = self.prepare(other)
        self.assertEqual(other_candidate.observe_use(other).grant_id, 'b' * 64)
        del other_candidate
        gc.collect()
        limited = self.prepare(max_file=8192, total=baseline + 4)
        for _ in range(2):
            with self.assertRaises(fdec.ModelUnavailableError):
                self.prepare_native(limited)
            self.assertEqual(limited.snapshot_budget()[0], baseline)
        del limited
        gc.collect()
        candidate = self.prepare()
        bundle = self.prepare_native(candidate)
        del bundle, candidate
        gc.collect()

    def test_only_one_concurrent_native_bundle(self):
        candidate = self.prepare()
        baseline, _ = candidate.snapshot_budget()
        barrier = threading.Barrier(3)
        results, errors = [], []
        def prepare():
            try:
                barrier.wait(timeout=5)
                results.append(self.prepare_native(candidate))
            except BaseException as error:
                errors.append(error)
        threads = [threading.Thread(target=prepare) for _ in range(2)]
        for worker in threads:
            worker.start()
        barrier.wait(timeout=5)
        for worker in threads:
            worker.join(10)
            self.assertFalse(worker.is_alive())
        self.assertEqual(len(results), 1)
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], fdec.BusyError)
        self.assertEqual(candidate.snapshot_budget()[0], baseline + 6)
        results.clear()
        gc.collect()
        self.assertEqual(candidate.snapshot_budget()[0], baseline)
        # Joined thread exceptions retain tracebacks that capture this candidate.
        # Release those cycles before the next test creates its own registry.
        errors.clear()
        del worker, threads, prepare, candidate
        gc.collect()

    @unittest.skipUnless(hasattr(os, 'fork'), 'POSIX fork is unavailable')
    def test_inherited_bundle_rejects_use_and_parent_remains_usable(self):
        script = r'''
import gc, os, signal, tempfile, time
from pathlib import Path
import fdemailclassifier as fdec
from test_candidate import fixture, hexdigest
with tempfile.TemporaryDirectory(prefix='fdec032-native-fork-') as name:
    root = Path(name)
    manifest, description, signed, _ = fixture(root)
    def prepare():
        return fdec.prepare_candidate(str(root), 65536, 196608, manifest,
                                      hexdigest(manifest), description, 'und', signed,
                                      shared_model_snapshots=os.environ['FDEC_SHARED_FORK'] == '1')
    candidate = prepare()
    native = candidate.prepare_native(signed)
    observation = native.recheck(signed)
    pid = os.fork()
    if pid == 0:
        try:
            for operation in (lambda: observation.grant_id, lambda: native.recheck(signed),
                              lambda: native.start_host_controlled(signed),
                              lambda: candidate.prepare_native(signed), prepare):
                try:
                    operation()
                except fdec.ModelUnavailableError:
                    continue
                os._exit(2)
            del observation, native, candidate
            gc.collect()
            os._exit(0)
        except BaseException:
            os._exit(3)
    deadline = time.monotonic() + 5
    while True:
        ready, status = os.waitpid(pid, os.WNOHANG)
        if ready:
            if not os.WIFEXITED(status) or os.WEXITSTATUS(status) != 0:
                raise RuntimeError('fork child rejected incorrectly')
            break
        if time.monotonic() >= deadline:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
            raise RuntimeError('fork child timed out')
        time.sleep(0.01)
    if native.recheck(signed).grant_id != 'a' * 64:
        raise RuntimeError('parent bundle changed')
'''
        env = os.environ.copy()
        env['PYTHONPATH'] = os.pathsep.join((str(Path(__file__).resolve().parent),
                                            str(Path(fdec.__file__).resolve().parent.parent)))
        modes = ('0', '1') if sys.platform == 'linux' and sys.maxsize > 2**32 else ('0',)
        for mode in modes:
            with self.subTest(shared_model_snapshots=mode):
                env['FDEC_SHARED_FORK'] = mode
                subprocess.run([sys.executable, '-B', '-c', script], env=env, check=True, timeout=15)
