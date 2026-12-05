#!/usr/bin/env python3
"""Prepare private, expressly synthetic authorities for startup-only probes."""
import hashlib
import json
import os
import stat
import sys
import types
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

ROOT = Path('/root/fdec272-release-20261205')
SOURCE = ROOT / 'source'
ORIGINAL = Path('/root/fdec265-full-smoke-20261205/cache')
QUANTIZED = Path('/root/fdec267-quantization-20261205/quantized-v1')
EVIDENCE = Path('/root/fdec267-quantization-20261205/progress-quantize-v1.json')
EVIDENCE_SHA = '0598e7ce089a762d0c19658f4d4d0a2bc218458fb08b85b5cc2bc1d75bcac82e'
TECHNICAL = Path('/root/fdec-linux-build-20261204/random-qwen.gguf')
TECHNICAL_SHA = '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'
ORIGINALS = {
    'provider_833': ('7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734', 1198182240),
    'provider_1234': ('af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f', 1198182240),
    'base_encoder': ('6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e', 1509347328),
}
PATH_ROLES = {
    'providers/833_step650/classifier-f16.gguf': 'provider_833',
    'providers/1234_step960/classifier-f16.gguf': 'provider_1234',
    'base/base-f16.gguf': 'base_encoder',
}


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def secure_file(path, private=True):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0:
        raise RuntimeError('invalid input file type or owner')
    if private and stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('input file is not private')


def identities():
    secure_file(EVIDENCE)
    if sha(EVIDENCE) != EVIDENCE_SHA:
        raise RuntimeError('quantization evidence identity mismatch')
    report = json.loads(EVIDENCE.read_bytes())
    if report.get('real_mail') is not False or report.get('pruning') is not False or report.get('originals_unchanged') is not True:
        raise RuntimeError('quantization evidence scope mismatch')
    values = {'F16': {}, 'Q8': {}, 'Q4': {}}
    for role, (digest, size) in ORIGINALS.items():
        values['F16'][role] = (ORIGINAL / f'{digest}.gguf', digest, size)
    format_names = {'Q8_0': 'Q8', 'Q4_K_M': 'Q4'}
    for entry in report['runs']:
        role, variant = entry['role'], entry['format']
        if role not in ORIGINALS or variant not in format_names:
            raise RuntimeError('unexpected quantization role')
        target = values[format_names[variant]]
        if role in target:
            raise RuntimeError('duplicate quantization role')
        target[role] = (QUANTIZED / f'{role}-{variant}.gguf', entry['sha256'], entry['size_bytes'])
    if any(set(roles) != set(ORIGINALS) for roles in values.values()):
        raise RuntimeError('incomplete quantization identity set')
    return values


def verify_inputs(values):
    for roles in values.values():
        for path, digest, size in roles.values():
            secure_file(path)
            if path.stat().st_size != size or sha(path) != digest:
                raise RuntimeError('private model identity mismatch')


def authority(manifest, description):
    digest = lambda value: hashlib.sha256(value).hexdigest()
    # Publicly documented test seed, not a project key or production authority.
    key = Ed25519PrivateKey.from_private_bytes(bytes([7]) * 32)
    status = encoded({'schema': 'fdec-private-use-status/v1', 'installation_sha256': 'd' * 64,
                      'revision': 5, 'issued_at': 120, 'expires_at': 180, 'revoked_grants': []})
    grant = encoded({'schema': 'fdec-private-use-grant/v2', 'grant_id': 'a' * 64,
                     'manifest_sha256': digest(manifest), 'description_sha256': digest(description),
                     'installation_sha256': 'd' * 64, 'purpose': 'fdfiles-private-classification/v1',
                     'evidence_sha256': 'e' * 64, 'not_before': 100, 'not_after': 200,
                     'languages': ['und']})
    return {'marker': 'SYNTHETIC TEST AUTHORITY; NOT AN ADMISSION',
            'issuer_public_key': key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex(),
            'grant': grant.hex(), 'grant_signature': key.sign(b'fdec-private-use-grant/v2\0' + grant).hex(),
            'status': status.hex(), 'status_signature': key.sign(b'fdec-private-use-status/v1\0' + status).hex(),
            'manifest_sha256': digest(manifest), 'description_sha256': digest(description),
            'installation_sha256': 'd' * 64, 'status_sha256': digest(status),
            'minimum_status_revision': 5, 'now_utc_seconds': 150,
            'maximum_status_age_seconds': 60, 'maximum_grant_lifetime_seconds': 100}


def prepare(values):
    # The existing public fixture produces small synthetic prompt and heads.
    sys.modules['fdemailclassifier'] = types.ModuleType('fdemailclassifier')
    sys.path.insert(0, str(SOURCE / 'bindings/python/tests'))
    from test_candidate import fixture
    fixture_dir = ROOT / 'synthetic-fixture'
    fixture_dir.mkdir(mode=0o700)
    raw_manifest, description, _, _ = fixture(fixture_dir)
    base = json.loads(raw_manifest)
    for name, roles in values.items():
        directory = ROOT / ('cache-' + name)
        directory.mkdir(mode=0o700)
        manifest = json.loads(raw_manifest)
        for entry in manifest['files']:
            path = entry['path']
            if path in PATH_ROLES:
                source, digest, size = roles[PATH_ROLES[path]]
                entry['sha256'], entry['size'] = digest, size
                target = directory / (digest + '.gguf')
            elif path == 'classifier.json':
                continue
            else:
                extension = Path(path).suffix
                source = fixture_dir / (entry['sha256'] + extension)
                target = directory / source.name
            if not target.exists():
                os.link(source, target, follow_symlinks=False)
        if base['schema'] != manifest['schema']:
            raise RuntimeError('fixture schema changed')
        manifest_bytes = encoded(manifest)
        (directory / 'manifest.bin').write_bytes(manifest_bytes)
        (directory / 'description.bin').write_bytes(description)
        (directory / 'authority.json').write_bytes(encoded(authority(manifest_bytes, description)))
    print('Synthetic-only manifests and private hard-linked caches prepared.')


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or stat.S_IMODE(ROOT.stat().st_mode) != 0o700:
        raise RuntimeError('private test root required')
    values = identities()
    verify_inputs(values)
    if sys.argv[1:] == ['--verify-only']:
        print('Original and quantized input identities verified.')
        return
    if sys.argv[1:]:
        raise RuntimeError('unexpected arguments')
    secure_file(TECHNICAL, private=False)
    if TECHNICAL.stat().st_size != 15676512 or sha(TECHNICAL) != TECHNICAL_SHA:
        raise RuntimeError('technical fixture identity mismatch')
    values['TECH'] = {role: (TECHNICAL, TECHNICAL_SHA, 15676512) for role in ORIGINALS}
    prepare(values)


if __name__ == '__main__':
    main()
