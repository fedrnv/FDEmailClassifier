#!/usr/bin/env python3
"""Check selected private inputs and stage only small, digest-named components."""

import hashlib
import json
import os
import stat
import zipfile
from pathlib import Path

ROOT = Path('/root/fdec087-receiver-20261130')
ZIP = ROOT / 'evaluated-classifier.zip'
DEST = ROOT / 'fdec265-full-smoke-20261205'
GGUF = ROOT / 'gguf-probe-selected-20261130'
ITEMS = {
    'providers/833_step650/classifier-f16.gguf': ('7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734', 1198182240, GGUF / 'providers/833_step650/classifier-f16.gguf'),
    'providers/1234_step960/classifier-f16.gguf': ('af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f', 1198182240, GGUF / 'providers/1234_step960/classifier-f16.gguf'),
    'base/base-f16.gguf': ('6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e', 1509347328, GGUF / 'base/base-f16.gguf'),
    'runtime-contract.json': ('09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c', 3821, None),
    'security/spam/model.safetensors': ('8712e96ea778f99e61f9fc0fe115f90c9e262a0addd9a460f9b6fa70d802af71', 4251, None),
    'security/phishing/model.safetensors': ('3986d55f8b83e5a56ead33692b2017c59a4e173092d3e4818ec2ec36df6314d8', 4251, None),
    'security/spam/calibration.json': ('f128dfde32c3ae62e720bd08927d2db2cf28b6ebdf672cf6990b2a9072cc46b3', 6055, None),
    'security/phishing/calibration.json': ('0abde56d2b09dde97a95724817e0afbdbba84e6851e990c14399f4194764113f', 6028, None),
}
MANIFEST_SHA = 'c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689'
DESCRIPTION_SHA = '5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'


def secure(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('private input permissions are not root-only')


def digest_file(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def check_bytes(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('protected metadata or component hash mismatch')


def main():
    if os.geteuid() != 0 or DEST.exists():
        raise RuntimeError('root and a new private destination are required')
    os.umask(0o077)
    secure(ZIP)
    with zipfile.ZipFile(ZIP) as archive:
        manifest = archive.read('evaluated-classifier/manifest.json')
        description = archive.read('evaluated-classifier/classifier.json')
        check_bytes(manifest, MANIFEST_SHA)
        check_bytes(description, DESCRIPTION_SHA)
        parsed = json.loads(manifest)
        entries = parsed['files']
        for path, (digest, size, source) in ITEMS.items():
            matches = [entry for entry in entries if entry['path'] == path]
            if len(matches) != 1 or matches[0]['sha256'] != digest or matches[0]['size'] != size:
                raise RuntimeError('selected artifact does not match authenticated manifest')
            if source is not None:
                secure(source)
                if source.stat().st_size != size or digest_file(source) != digest:
                    raise RuntimeError('selected GGUF identity mismatch')
        small = {}
        for path, (digest, size, source) in ITEMS.items():
            if source is None:
                data = archive.read('evaluated-classifier/' + path)
                check_bytes(data, digest)
                if len(data) != size:
                    raise RuntimeError('selected component size mismatch')
                small[digest + Path(path).suffix] = data
    DEST.mkdir(mode=0o700)
    cache = DEST / 'cache'
    cache.mkdir(mode=0o700)
    for name, data in small.items():
        with (cache / name).open('xb') as target:
            target.write(data)
    for name, data in [('manifest.bin', manifest), ('description.bin', description)]:
        with (DEST / name).open('xb') as target:
            target.write(data)
    print(json.dumps({'model_files_verified': 3, 'small_components_staged': len(small),
                      'manifest_sha256': MANIFEST_SHA, 'description_sha256': DESCRIPTION_SHA}))


if __name__ == '__main__':
    main()
