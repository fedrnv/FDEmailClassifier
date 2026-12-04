"""Synthetic selected cache; test signatures use an independent public test vector."""
import gc
import hashlib
import json
import os
from pathlib import Path
import pickle
import struct
import subprocess
import sys
import tempfile
import threading
import unittest

import fdemailclassifier as fdec

PUBLIC = bytes.fromhex('d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a')
STATUS_SIGNATURE = bytes.fromhex('30864e4f5f803f0b726fb8a3c48b41be38030041ca2f0d5483db7552e256c619515ddad91b2c02c985981825549727863eccfaf4abb5f6eeb8917c7f607cd40c')
REVOKED_SIGNATURE = bytes.fromhex('21aa6b9bf39cf5b77bb5b8f39b1c94afbb68f2ace88217fc570963411f633ff7351ec99cee80b9299ebcbda42cae45c05693735162095f0084a8397611cc9202')
GRANT_SIGNATURE = bytes.fromhex('1c1f4a2268f9d6142fee0b3128b1128c9a70be8ca2252e96cfefb46a873c3e00bb770f0fcc21020a732192f3acc0d3d986504ec15468b6f43954187d9a0f2402')
OTHER_GRANT_SIGNATURE = bytes.fromhex('5cad7412e9ff640dcfb4591b847a560c75402c654f56db2b1aad6a9a140b376a58608c607d9dc48887aa9f07191b8053e304278481f4e6e8494f84fcad046d01')
V1_GRANT_SIGNATURE = bytes.fromhex('693237ac0ab89affda4332472a8997c46f5cf1987ac551ac20348798f530c25b45e34e43bc978f662929e3c45294ad410897a3cdd615200e4cb626bba4800104')


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def hexdigest(data):
    return hashlib.sha256(data).hexdigest()


def fixture(root):
    def put(extension, data):
        digest = hexdigest(data)
        (root / f'{digest}.{extension}').write_bytes(data)
        return digest

    prompt = encoded({'schema':'fdec-mlx-classifier-inference/v1', 'training_prompt_sha256':'a'*64,
        'system':'Synthetic system.', 'message_encoding':'system-then-user-canonical-subject-body-json/v1',
        'chat_template_options':{'tokenize':True,'return_dict':False,'add_generation_prompt':True,'enable_thinking':False},
        'model_id':'Qwen/Qwen3-0.6B','model_revision':'c1899de289a04d12100db370d81485cdf75e47ca',
        'max_prompt_tokens':2048,'max_new_tokens':512,'decoding':'greedy-stop-strict-classification-json/v1'})
    ids = {'provider_833':put('gguf', b'a\x01'), 'provider_1234':put('gguf', b'b\x01'),
           'base':put('gguf', b'c\x01'), 'prompt':put('json', prompt)}
    def security(bias, role):
        header = encoded({'__metadata__':None, 'bias':{'dtype':'F32','shape':[1],'data_offsets':[0,4]},
                          'weight':{'dtype':'F32','shape':[1,1024],'data_offsets':[4,4100]}})
        head = put('safetensors', struct.pack('<Q', len(header)) + header + struct.pack('<f', bias) + bytes(4096))
        calibration = encoded({'schema':'fdec-margin-calibration/v1','score_kind':'binary-logit-margin/v1',
            'probabilities_estimated':False,'fit_role':'validation-only',
            'model':{'id':'synthetic','revision':'synthetic','sha256':head}, 'min_class_support':20,
            'min_tail_support':20,'policies':{'und':{role:{'status':'supported','reason':'empirical_tails',
                'minimum':-3.0,'maximum':3.0,'negative_cut':-1.0,'positive_cut':1.0,'threshold':0.0,
                'negative_support':30,'positive_support':30,'unmeasured_validation_rows':0}}}})
        return head, put('json', calibration)
    ids['spam_head'], ids['spam_calibration'] = security(1.0, 'security:spam')
    ids['phishing_head'], ids['phishing_calibration'] = security(-1.0, 'security:phishing')
    description = encoded({'schema':'fdec-frozen-selected-classifier/v1','selection_role':'validation',
        'test_inferred_rows':0,'security_encoder_input':'canonical-subject-body-2048-tokens-or-abstain/v1',
        'general':{'data_role':'validation','provisional':False,'allow_fallback':True,
            'route':{'topics':'833_step650','priority':'1234_step960','suggested_action':'1234_step960'}},
        'general_providers':{
            '833_step650':{'provider':'833_step650','test_inferred_rows':0,'inference_contract_sha256':ids['prompt']},
            '1234_step960':{'provider':'1234_step960','test_inferred_rows':0,'inference_contract_sha256':ids['prompt']}},
        'security':{'spam':{'head':'spam','weights_sha256':ids['spam_head'],'calibration_sha256':ids['spam_calibration']},
                    'phishing':{'head':'phishing','weights_sha256':ids['phishing_head'],'calibration_sha256':ids['phishing_calibration']}}})
    paths = [('providers/833_step650/classifier-f16.gguf', ids['provider_833'], 'gguf'),
             ('providers/1234_step960/classifier-f16.gguf', ids['provider_1234'], 'gguf'),
             ('base/base-f16.gguf', ids['base'], 'gguf'), ('runtime-contract.json', ids['prompt'], 'json'),
             ('security/spam/model.safetensors', ids['spam_head'], 'safetensors'),
             ('security/phishing/model.safetensors', ids['phishing_head'], 'safetensors'),
             ('security/spam/calibration.json', ids['spam_calibration'], 'json'),
             ('security/phishing/calibration.json', ids['phishing_calibration'], 'json')]
    files = [{'path':name,'sha256':digest,'size':(root / f'{digest}.{extension}').stat().st_size}
             for name, digest, extension in paths]
    files.append({'path':'classifier.json','sha256':hexdigest(description),'size':len(description)})
    manifest = encoded({'schema':'fdec-model-candidate/v1','files':files,'hmac_sha256':'0'*64,
                        'public_weight_redistribution_approved':False,'context':{}})
    status = encoded({'schema':'fdec-private-use-status/v1','installation_sha256':'d'*64,
                      'revision':5,'issued_at':120,'expires_at':180,'revoked_grants':[]})
    grant = encoded({'schema':'fdec-private-use-grant/v2','grant_id':'a'*64,
        'manifest_sha256':hexdigest(manifest),'description_sha256':hexdigest(description),
        'installation_sha256':'d'*64,'purpose':'fdfiles-private-classification/v1',
        'evidence_sha256':'e'*64,'not_before':100,'not_after':200,'languages':['und']})
    signed = {'issuer_public_key':PUBLIC,'grant':grant,'grant_signature':GRANT_SIGNATURE,
        'status':status,'status_signature':STATUS_SIGNATURE,'manifest_sha256':hexdigest(manifest),
        'description_sha256':hexdigest(description),'installation_sha256':'d'*64,
        'status_sha256':hexdigest(status),'minimum_status_revision':5,'now_utc_seconds':150,
        'maximum_status_age_seconds':60,'maximum_grant_lifetime_seconds':100}
    return manifest, description, signed, ids


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='fdec032-candidate-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest, self.description, self.signed, self.ids = fixture(self.root)

    def prepare(self, signed=None, *, language='und', max_file=65536, total=196608):
        return fdec.prepare_candidate(str(self.root), max_file, total, self.manifest,
             hexdigest(self.manifest), self.description, language, self.signed if signed is None else signed)

    def test_candidate_observation_snapshot_and_process_budget_lifetime(self):
        candidate = self.prepare()
        observation = candidate.observe_use(self.signed)
        self.assertEqual(observation.grant_id, 'a'*64)
        self.assertEqual(observation.grant_digest, hexdigest(self.signed['grant']))
        self.assertEqual(observation.manifest_digest, hexdigest(self.manifest))
        self.assertEqual(observation.description_digest, hexdigest(self.description))
        self.assertEqual(observation.issuer_public_key, PUBLIC)
        self.assertEqual(observation.language, 'und')
        self.assertEqual(observation.status_revision, 5)
        self.assertEqual(observation.grant_window, (100,200))
        self.assertEqual(observation.status_window, (120,180))
        used, limit = candidate.snapshot_budget()
        self.assertGreater(used, 0)
        self.assertEqual(limit, 196608)
        with self.assertRaises((AttributeError, TypeError)):
            observation.grant_id = 'b'*64
        for cls in (fdec.PreliminaryCandidate, fdec.PreliminaryUseObservation):
            with self.assertRaises(TypeError):
                cls()
        for value in (candidate, observation):
            with self.assertRaises((TypeError, pickle.PicklingError)):
                pickle.dumps(value)
        del value
        path = self.root / (self.ids['provider_833'] + '.gguf')
        path.write_bytes(b'changed')
        self.assertEqual(candidate.observe_use(self.signed).grant_id, 'a'*64)
        with self.assertRaises(fdec.BusyError):
            self.prepare()
        del candidate
        gc.collect()
        with self.assertRaises(fdec.BusyError):
            self.prepare()
        del observation
        gc.collect()
        with self.assertRaises(fdec.ModelUnavailableError):
            self.prepare()
        path.write_bytes(b'a\x01')
        candidate = self.prepare()
        del candidate
        gc.collect()
        late_file = self.root / (self.ids['phishing_calibration'] + '.json')
        original = late_file.read_bytes()
        try:
            late_file.write_bytes(b'changed after earlier snapshots')
            with self.assertRaises(fdec.ModelUnavailableError):
                self.prepare()
        finally:
            late_file.write_bytes(original)
        candidate = self.prepare()
        del candidate
        gc.collect()
        with self.assertRaises(fdec.ModelUnavailableError):
            fdec.Classifier()

    def test_invalid_inputs_and_signature_do_not_retain_permit(self):
        for bad in (dict(self.signed, grant=b'x'*(4096+1)), dict(self.signed, now_utc_seconds=True),
                    dict(self.signed, status_signature=bytes(64)), dict(self.signed, manifest_sha256='0'*64)):
            with self.subTest(field=repr(tuple(bad.keys()))):
                with self.assertRaises((fdec.InvalidInputError, fdec.ModelUnavailableError)):
                    self.prepare(bad)
                candidate = self.prepare()
                del candidate
                gc.collect()
        for max_file, total in ((0,1), (2,1), (1, 8*1024**3+1), (True,65536)):
            with self.assertRaises(fdec.InvalidInputError):
                self.prepare(max_file=max_file, total=total)
        with self.assertRaises(fdec.ModelUnavailableError):
            self.prepare(language='en')
        for language in ('Ж' * 100000, '\ud800private-synthetic-sentinel'):
            with self.assertRaises(fdec.InvalidInputError) as caught:
                self.prepare(language=language)
            self.assertNotIn('private-synthetic-sentinel', str(caught.exception))
            self.assertIsNone(caught.exception.__context__)
        class CallbackKey(str):
            calls = 0
            def __hash__(self):
                type(self).calls += 1
                return super().__hash__()
            def __eq__(self, other):
                type(self).calls += 1
                return super().__eq__(other)
        poisoned = {CallbackKey(key) if key == 'grant' else key:value for key, value in self.signed.items()}
        CallbackKey.calls = 0
        with self.assertRaises(fdec.InvalidInputError):
            self.prepare(poisoned)
        self.assertEqual(CallbackKey.calls, 0)
        candidate = self.prepare()
        del candidate
        gc.collect()

    def test_recheck_rejects_changed_signed_grant_revocation_and_time(self):
        candidate = self.prepare()
        legacy = dict(self.signed)
        legacy_grant = json.loads(legacy['grant'])
        legacy_grant['schema'] = 'fdec-private-use-grant/v1'
        del legacy_grant['languages']
        legacy['grant'] = encoded(legacy_grant)
        legacy['grant_signature'] = V1_GRANT_SIGNATURE
        with self.assertRaises(fdec.ModelUnavailableError):
            candidate.observe_use(legacy)
        altered = dict(self.signed)
        grant = json.loads(altered['grant'])
        grant['grant_id'] = 'b'*64
        altered['grant'] = encoded(grant)
        altered['grant_signature'] = OTHER_GRANT_SIGNATURE
        status = json.loads(altered['status'])
        status['revoked_grants'] = ['a'*64]
        altered['status'] = encoded(status)
        altered['status_signature'] = REVOKED_SIGNATURE
        altered['status_sha256'] = hexdigest(altered['status'])
        with self.assertRaises(fdec.ModelUnavailableError):
            candidate.observe_use(altered)
        for bad in (dict(self.signed, now_utc_seconds=180),
                    dict(self.signed, minimum_status_revision=6),
                    dict(self.signed, installation_sha256='c'*64),
                    dict(self.signed, status_signature=bytes(64))):
            with self.assertRaises(fdec.ModelUnavailableError):
                candidate.observe_use(bad)
        self.assertEqual(candidate.observe_use(self.signed).grant_id, 'a'*64)
        del candidate
        gc.collect()
        replacement = self.prepare(altered)
        self.assertEqual(replacement.observe_use(altered).grant_id, 'b'*64)

    def test_only_one_concurrent_candidate(self):
        barrier = threading.Barrier(3)
        results, errors = [], []
        def prepare():
            try:
                barrier.wait(timeout=3)
                results.append(self.prepare())
            except BaseException as error:
                errors.append(error)
        threads = [threading.Thread(target=prepare) for _ in range(2)]
        for thread in threads:
            thread.start()
        barrier.wait(timeout=3)
        for thread in threads:
            thread.join(5)
            self.assertFalse(thread.is_alive())
        self.assertEqual(len(results), 1)
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], fdec.BusyError)
        results.clear()
        gc.collect()

    @unittest.skipUnless(hasattr(os, 'fork'), 'POSIX fork is unavailable')
    def test_quiescent_fork_rejects_inherited_handles_in_isolated_process(self):
        script = r'''
import gc, os, signal, tempfile, time
from pathlib import Path
import fdemailclassifier as fdec
from test_candidate import fixture, hexdigest
with tempfile.TemporaryDirectory(prefix='fdec032-fork-') as name:
    root = Path(name)
    manifest, description, signed, _ = fixture(root)
    def prepare():
        return fdec.prepare_candidate(str(root), 65536, 196608, manifest,
                                      hexdigest(manifest), description, 'und', signed)
    candidate = prepare()
    observation = candidate.observe_use(signed)
    pid = os.fork()
    if pid == 0:
        try:
            for operation in (lambda: observation.grant_id, lambda: candidate.observe_use(signed), prepare):
                try:
                    operation()
                except fdec.ModelUnavailableError:
                    continue
                os._exit(2)
            del observation, candidate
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
    if candidate.observe_use(signed).grant_id != 'a' * 64:
        raise RuntimeError('parent candidate changed')
'''
        env = os.environ.copy()
        env['PYTHONPATH'] = os.pathsep.join((str(Path(__file__).resolve().parent),
                                            str(Path(fdec.__file__).resolve().parent.parent)))
        subprocess.run([sys.executable, '-B', '-c', script], env=env, check=True, timeout=15)


if __name__ == '__main__':
    unittest.main()
