#!/usr/bin/env python3
"""Create an expressly synthetic signing fixture, not a real-use grant."""

import hashlib
import json
import os
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

ROOT = Path('/root/fdec265-full-smoke-20261205')
MANIFEST_SHA = 'c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689'
DESCRIPTION_SHA = '5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def digest(value):
    return hashlib.sha256(value).hexdigest()


def main():
    os.umask(0o077)
    manifest = (ROOT / 'manifest.bin').read_bytes()
    description = (ROOT / 'description.bin').read_bytes()
    if digest(manifest) != MANIFEST_SHA or digest(description) != DESCRIPTION_SHA:
        raise RuntimeError('unexpected selected metadata')
    # This fixed seed is a public test fixture, never a project credential.
    key = Ed25519PrivateKey.from_private_bytes(bytes([7]) * 32)
    status = encoded({'schema': 'fdec-private-use-status/v1', 'installation_sha256': 'd' * 64,
                      'revision': 5, 'issued_at': 120, 'expires_at': 180, 'revoked_grants': []})
    grant = encoded({'schema': 'fdec-private-use-grant/v2', 'grant_id': 'a' * 64,
                     'manifest_sha256': MANIFEST_SHA, 'description_sha256': DESCRIPTION_SHA,
                     'installation_sha256': 'd' * 64, 'purpose': 'fdfiles-private-classification/v1',
                     'evidence_sha256': 'e' * 64, 'not_before': 100, 'not_after': 200,
                     'languages': ['und']})
    fixture = {'marker': 'SYNTHETIC TEST AUTHORITY; NOT AN ADMISSION',
               'issuer_public_key': key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex(),
               'grant': grant.hex(),
               'grant_signature': key.sign(b'fdec-private-use-grant/v2\0' + grant).hex(),
               'status': status.hex(),
               'status_signature': key.sign(b'fdec-private-use-status/v1\0' + status).hex(),
               'manifest_sha256': MANIFEST_SHA, 'description_sha256': DESCRIPTION_SHA,
               'installation_sha256': 'd' * 64, 'status_sha256': digest(status),
               'minimum_status_revision': 5, 'now_utc_seconds': 150,
               'maximum_status_age_seconds': 60, 'maximum_grant_lifetime_seconds': 100}
    with (ROOT / 'synthetic-test-authority.json').open('x', encoding='ascii') as target:
        json.dump(fixture, target, sort_keys=True, separators=(',', ':'))
    print('Synthetic test-only authority fixture created.')


if __name__ == '__main__':
    main()
