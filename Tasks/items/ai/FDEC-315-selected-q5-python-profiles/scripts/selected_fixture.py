#!/usr/bin/env python3
"""Build test-only Q5 lineage and signed observations, never real authority."""
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

TEST_PUBLIC = bytes.fromhex('d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a')
TEST_KEY = bytes.fromhex('302e020100300506032b657004220420'
                         '9d61b19deffd5a60ba844af492ec2cc4'
                         '4449c5697b326919703bac031cae7f60')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def digest(value):
    return hashlib.sha256(value).hexdigest()


def lineage(manifest_bytes, metadata):
    document = json.loads(manifest_bytes)
    files = document.get('files') if isinstance(document, dict) else None
    if not isinstance(files, list) or not isinstance(metadata, dict) or set(metadata) != {'q5_sha256', 'q5_size'}:
        raise ValueError('invalid fixture inputs')

    def checked(identity, size):
        if (not isinstance(identity, str) or re.fullmatch('[0-9a-f]{64}', identity) is None
                or identity == '0' * 64 or type(size) is not int or size <= 0):
            raise ValueError('invalid fixture identity')
        return {'sha256': identity, 'size': size}

    def entry(name):
        matches = [item for item in files if isinstance(item, dict) and item.get('path') == name]
        if len(matches) != 1:
            raise ValueError('missing or ambiguous fixture component')
        return checked(matches[0].get('sha256'), matches[0].get('size'))

    return canonical({'schema': 'fdec-quantized-shared-lineage/v1',
                      'original_manifest_sha256': digest(manifest_bytes),
                      'original_base': entry('base/base-f16.gguf'),
                      'derivative': checked(metadata['q5_sha256'], metadata['q5_size']),
                      'format': 'Q5_K_M',
                      'adapter_833': entry('providers/833_step650/adapter-f16.gguf'),
                      'adapter_1234': entry('providers/1234_step960/adapter-f16.gguf')})


def test_observations(original, derivative, description, scratch):
    """Use the public RFC 8032 test vector, never project or real-use keys."""
    installation = 'd' * 64
    status = canonical({'schema': 'fdec-private-use-status/v1', 'installation_sha256': installation,
                        'revision': 5, 'issued_at': 120, 'expires_at': 10100, 'revoked_grants': []})
    with tempfile.TemporaryDirectory(prefix='test-signing-', dir=scratch) as directory:
        folder = Path(directory)
        key, message = folder / 'public-test-key.der', folder / 'message'
        key.write_bytes(TEST_KEY)

        def sign(domain, body):
            message.write_bytes(domain + body)
            return subprocess.run(['openssl', 'pkeyutl', '-sign', '-rawin', '-keyform', 'DER',
                                   '-inkey', str(key), '-in', str(message)], check=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

        status_signature = sign(b'fdec-private-use-status/v1\0', status)

        def grant_for(target, grant_id):
            grant = canonical({'schema': 'fdec-private-use-grant/v2', 'grant_id': grant_id * 64,
                               'manifest_sha256': digest(target), 'description_sha256': digest(description),
                               'installation_sha256': installation, 'purpose': 'fdfiles-private-classification/v1',
                               'evidence_sha256': 'e' * 64, 'not_before': 100, 'not_after': 10100,
                               'languages': ['und']})
            return {'issuer_public_key': TEST_PUBLIC, 'grant': grant,
                    'grant_signature': sign(b'fdec-private-use-grant/v2\0', grant),
                    'status': status, 'status_signature': status_signature, 'manifest_sha256': digest(target),
                    'description_sha256': digest(description), 'installation_sha256': installation,
                    'status_sha256': digest(status), 'minimum_status_revision': 5,
                    'now_utc_seconds': 150, 'maximum_status_age_seconds': 10000,
                    'maximum_grant_lifetime_seconds': 10000}
        return grant_for(original, 'a'), grant_for(derivative, 'b')
