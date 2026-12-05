#!/usr/bin/env python3
"""Bind exact selected metadata and model formats to test-only authority."""
import hashlib
import json
import os
import stat
import subprocess
import types
from pathlib import Path

ROOT=Path('/root/fdec280-full-v4-20261205')
DATA=Path('/root/fdec272-release-20261205')
ORIGINAL=Path('/root/fdec265-full-smoke-20261205')
VERIFIER=DATA/'source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py'
VERIFIER_SHA='16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7'
MANIFEST_SHA='c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689'
DESCRIPTION_SHA='5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'
PRIVATE=Path('/root/fdec279-private-v3-20261205')

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

os.umask(0o077)
if os.geteuid()!=0: raise RuntimeError('private root required')
for path in (Path('/root'),ROOT,ROOT/'cases'):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('private output directory invalid')
source=VERIFIER.read_bytes()
if hashlib.sha256(source).hexdigest()!=VERIFIER_SHA: raise RuntimeError('fixture verifier changed')
fixture=types.ModuleType('fixture')
exec(compile(source,str(VERIFIER),'exec'),fixture.__dict__)
for path,digest in ((PRIVATE/'verify_builds.py','bf4920be487594ef4965be9d95bfacd0e92379b8e03c158643b61d48cc16e4cb'),
                    (PRIVATE/'source-identities.json','a7d539e258195cb6dbe9274246c52c27086cc76a1ee59c74c308302b5a9681b2')):
    info=path.lstat(); parent=PRIVATE.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o022 or not stat.S_ISDIR(parent.st_mode) or parent.st_uid!=0 or stat.S_IMODE(parent.st_mode)!=0o700:
        raise RuntimeError('published runtime verifier permissions invalid')
    if sha(path)!=digest: raise RuntimeError('published runtime verifier mismatch')
subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',
                '/usr/bin/python3','-I','-B',str(PRIVATE/'verify_builds.py')],stdin=subprocess.DEVNULL,check=True)
values=fixture.identities(); fixture.verify_inputs(values)
manifest_path=ORIGINAL/'manifest.bin'; description_path=ORIGINAL/'description.bin'
fixture.secure_file(manifest_path); fixture.secure_file(description_path)
if sha(manifest_path)!=MANIFEST_SHA or sha(description_path)!=DESCRIPTION_SHA: raise RuntimeError('original metadata mismatch')
manifest=json.loads(manifest_path.read_bytes()); desc=description_path.read_bytes()
if manifest.get('public_weight_redistribution_approved') is not False or 'hmac_sha256' not in manifest:
    raise RuntimeError('original manifest scope mismatch')
for fmt in ('F16','Q8','Q4'):
    selected=json.loads(manifest_path.read_bytes())
    selected['hmac_sha256']='0'*64
    required=set(fixture.PATH_ROLES) | {'classifier.json','runtime-contract.json',
        'security/spam/model.safetensors','security/phishing/model.safetensors',
        'security/spam/calibration.json','security/phishing/calibration.json'}
    selected['files']=[entry for entry in selected['files'] if entry['path'] in required]
    if len(selected['files'])!=len(required): raise RuntimeError('required metadata inventory mismatch')
    cache=ROOT/('cache-'+fmt); cache.mkdir(mode=0o700)
    found=set()
    for entry in selected['files']:
        name=entry['path']; role=fixture.PATH_ROLES.get(name)
        if name=='classifier.json':
            if entry['sha256']!=DESCRIPTION_SHA or entry['size']!=len(desc): raise RuntimeError('description mismatch')
            continue
        if role:
            if role in found: raise RuntimeError('duplicate model role')
            found.add(role); source,digest,size=values[fmt][role]
            entry['sha256'],entry['size']=digest,size
        else:
            source=ORIGINAL/'cache'/(entry['sha256']+Path(name).suffix)
            fixture.secure_file(source)
            if source.stat().st_size!=entry['size'] or sha(source)!=entry['sha256']:
                raise RuntimeError('selected metadata mismatch')
        target=cache/(entry['sha256']+Path(name).suffix)
        if not target.exists(): os.link(source,target,follow_symlinks=False)
    if found!=set(fixture.PATH_ROLES.values()): raise RuntimeError('incomplete model set')
    raw=fixture.encoded(selected)
    (cache/'manifest.bin').write_bytes(raw); (cache/'description.bin').write_bytes(desc)
    (cache/'authority.json').write_bytes(fixture.encoded(fixture.authority(raw,desc)))
print('Prepared three protected full-profile test fixtures with original metadata.')
