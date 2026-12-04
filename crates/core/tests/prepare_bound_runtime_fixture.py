# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
"""Create public synthetic signed vectors for the ignored selected-runtime test.

Run with an isolated Python environment containing cryptography. The fixed
signing seeds below are public test-only constants, not project credentials.
The destination must not already exist. No trained weights or real email are used.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import types

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    parser.add_argument('--technical-model', type=Path)
    args = parser.parse_args()
    destination = args.destination
    if not destination.is_absolute() or destination.exists():
        parser.error('destination must be an absolute, new path')
    technical = None
    if args.technical_model is not None:
        # Only the published random-weight technical fixture is accepted. This
        # test helper must not copy trained or otherwise unidentified weights.
        if not args.technical_model.is_absolute() or args.technical_model.stat().st_size != 15676512:
            parser.error('technical model must be the fixed random-weight fixture')
        technical = args.technical_model.read_bytes()
        if hashlib.sha256(technical).hexdigest() != '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6':
            parser.error('technical model must be the fixed random-weight fixture')
    source = Path(__file__).resolve().parents[3] / 'bindings/python/tests/test_candidate.py'
    text = source.read_text(encoding='utf-8').replace('\r\n', '\n').encode('utf-8')
    blob = hashlib.sha1(b'blob ' + str(len(text)).encode('ascii') + b'\0' + text).hexdigest()
    if blob != '82531fc8e4a53428979be77ecb32693d6f7f7e0c':
        raise RuntimeError('synthetic candidate fixture source changed')
    # The fixture function uses no SDK call. Do not load a native extension just
    # to produce its synthetic byte files.
    sys.modules['fdemailclassifier'] = types.ModuleType('fdemailclassifier')
    namespace = {'__name__': 'fdec_public_fixture'}
    exec(compile(text, str(source), 'exec'), namespace)
    destination.mkdir(mode=0o700)
    manifest, description, original, _ = namespace['fixture'](destination)
    encode = namespace['encoded']
    digest = lambda value: hashlib.sha256(value).hexdigest()
    if technical is not None:
        model = json.loads(manifest)
        model_paths = {'providers/833_step650/classifier-f16.gguf',
                       'providers/1234_step960/classifier-f16.gguf',
                       'base/base-f16.gguf'}
        found = set()
        for entry in model['files']:
            if entry['path'] in model_paths:
                found.add(entry['path'])
                entry['sha256'], entry['size'] = digest(technical), len(technical)
        if found != model_paths:
            raise RuntimeError('synthetic model roles missing')
        with (destination / f'{digest(technical)}.gguf').open('xb') as output:
            output.write(technical)
        manifest = encode(model)
    # This deterministic key is used only for fabricated public test data.
    test_key = Ed25519PrivateKey.from_private_bytes(bytes([7]) * 32)
    other_test_key = Ed25519PrivateKey.from_private_bytes(bytes([8]) * 32)
    public = lambda key: key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    sign_grant = lambda key, data: key.sign(b'fdec-private-use-grant/v2\0' + data)
    sign_status = lambda key, data: key.sign(b'fdec-private-use-status/v1\0' + data)
    grant_a_value = json.loads(original['grant'])
    grant_a_value['manifest_sha256'] = digest(manifest)
    grant_a = encode(grant_a_value)
    grant_b_value = json.loads(grant_a)
    grant_b_value['grant_id'] = 'b' * 64
    grant_b = encode(grant_b_value)
    status5 = original['status']
    status6_value = json.loads(status5)
    status6_value['revision'] = 6
    status6 = encode(status6_value)
    files = {'manifest.bin': manifest, 'description.bin': description,
             'issuer.bin': public(test_key), 'grant-a.bin': grant_a,
             'grant-a.sig': sign_grant(test_key, grant_a), 'grant-b.bin': grant_b,
             'grant-b.sig': sign_grant(test_key, grant_b), 'status-5.bin': status5,
             'status-5.sig': sign_status(test_key, status5), 'status-6-current.bin': status6,
             'status-6-current.sig': sign_status(test_key, status6)}
    base_manifest, base_description = json.loads(manifest), json.loads(description)
    for variant in ('manifest', 'description', 'language', 'issuer'):
        model = json.loads(json.dumps(base_manifest))
        descriptor = json.loads(json.dumps(base_description))
        grant = json.loads(grant_a)
        key = other_test_key if variant == 'issuer' else test_key
        if variant == 'manifest':
            model['context'] = {'synthetic_variant': 1}
        if variant == 'description':
            descriptor['synthetic_variant'] = 'different'
            payload = encode(descriptor)
            for entry in model['files']:
                if entry['path'] == 'classifier.json':
                    entry['sha256'], entry['size'] = digest(payload), len(payload)
        if variant == 'language':
            grant['languages'] = ['de', 'und']
        model_bytes, descriptor_bytes = encode(model), encode(descriptor)
        grant['manifest_sha256'] = digest(model_bytes)
        grant['description_sha256'] = digest(descriptor_bytes)
        grant_bytes = encode(grant)
        parts = {'manifest.bin': model_bytes, 'description.bin': descriptor_bytes,
                 'issuer.bin': public(key), 'grant.bin': grant_bytes,
                 'grant.sig': sign_grant(key, grant_bytes), 'status.bin': status5,
                 'status.sig': sign_status(key, status5)}
        files.update({f'variant-{variant}-{name}': value for name, value in parts.items()})
    for name, value in files.items():
        with (destination / name).open('xb') as output:
            output.write(value)
    print(f'Created {len(files)} public synthetic signed fixture files.')


if __name__ == '__main__':
    main()
