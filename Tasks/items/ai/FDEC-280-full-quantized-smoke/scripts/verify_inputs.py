#!/usr/bin/env python3
"""Recheck original artifacts, derived model bindings and test fixtures."""
import hashlib
import json
import os
import stat
import subprocess
import sys
import types
from pathlib import Path

ROOT=Path('/root/fdec280-full-v4-20261205')
if os.geteuid()!=0: raise RuntimeError('private root required')
for path in (Path('/root'),ROOT,ROOT/'cases'):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('private output directory invalid')
if os.path.lexists(ROOT/'__pycache__'): raise RuntimeError('unexpected harness bytecode cache')
sys.path.insert(0,str(ROOT))
from full_case import WRAPPER_SHA, initial_save, secure_output_directory, secure_runtime_package, normalized_sha
DATA=Path('/root/fdec272-release-20261205')
ORIGINAL=Path('/root/fdec265-full-smoke-20261205')
PRIVATE=Path('/root/fdec279-private-v3-20261205')
SOURCE=DATA/'source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py'
SOURCE_SHA='16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7'
MANIFEST_SHA='c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689'
DESC_SHA='5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

if sys.argv[1:] not in (['--before'],['--after']): raise RuntimeError('invalid verification stage')
stage=sys.argv[1][2:]
secure_output_directory()
source=SOURCE.read_bytes()
if hashlib.sha256(source).hexdigest()!=SOURCE_SHA: raise RuntimeError('fixture verifier changed')
fixture=types.ModuleType('fixture')
exec(compile(source,str(SOURCE),'exec'),fixture.__dict__)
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
if sha(manifest_path)!=MANIFEST_SHA or sha(description_path)!=DESC_SHA: raise RuntimeError('original metadata mismatch')
original={row['path']:row for row in json.loads(manifest_path.read_bytes())['files']}
desc=description_path.read_bytes()
required=set(fixture.PATH_ROLES) | {'classifier.json','runtime-contract.json',
        'security/spam/model.safetensors','security/phishing/model.safetensors',
        'security/spam/calibration.json','security/phishing/calibration.json'}
for fmt in ('F16','Q8','Q4'):
    cache=ROOT/('cache-'+fmt); manifest_path=cache/'manifest.bin'; description_path=cache/'description.bin'; auth_path=cache/'authority.json'
    for path in (manifest_path,description_path,auth_path): fixture.secure_file(path)
    raw=manifest_path.read_bytes(); selected=json.loads(raw); actual_desc=description_path.read_bytes()
    if actual_desc!=desc or selected.get('hmac_sha256')!='0'*64 or selected.get('public_weight_redistribution_approved') is not False:
        raise RuntimeError('test manifest mismatch')
    if json.loads(auth_path.read_bytes())!=fixture.authority(raw,desc): raise RuntimeError('test authority mismatch')
    entries=selected['files']
    if len(entries)!=len(required) or {r['path'] for r in entries}!=required: raise RuntimeError('manifest inventory mismatch')
    for row in entries:
        name=row['path']; role=fixture.PATH_ROLES.get(name)
        if role:
            if (row['sha256'],row['size']) != (values[fmt][role][1],values[fmt][role][2]): raise RuntimeError('model-role mismatch')
        else:
            if (row['sha256'],row['size']) != (original[name]['sha256'],original[name]['size']): raise RuntimeError('original metadata mismatch')
        path=description_path if name=='classifier.json' else cache/(row['sha256']+Path(name).suffix)
        fixture.secure_file(path)
        if path.stat().st_size!=row['size'] or sha(path)!=row['sha256']: raise RuntimeError('fixture component mismatch')
corpus=ROOT/'corpus.json'; sidecar=ROOT/'corpus.sha256'; fixture.secure_file(corpus); fixture.secure_file(sidecar)
if sha(corpus)!=sidecar.read_text(encoding='ascii').strip(): raise RuntimeError('corpus changed')
data=json.loads(corpus.read_bytes()); rows=data['rows']
if data.get('source')!='newly_invented' or data.get('schema')!='fdec-artificial-safety-smoke/v1' or len(rows)!=24 or [r['index'] for r in rows]!=list(range(24)):
    raise RuntimeError('corpus inventory mismatch')
if any(sum(r['group']==name for r in rows)!=8 for name in ('phishing','spam','ordinary')): raise RuntimeError('corpus label mismatch')
package=secure_runtime_package(); wrapper=package/'fdemailclassifier/__init__.py'
if normalized_sha(wrapper)!=WRAPPER_SHA: raise RuntimeError('runtime wrapper changed')
attestation={'stage':stage,'phase':'complete','corpus_sha256':sha(corpus),
             'runtime_sha256':sha(package/'fdemailclassifier/_native.so'),
             'wrapper_raw_sha256':sha(wrapper),'wrapper_normalized_sha256':normalized_sha(wrapper),
             'manifest_sha256':{fmt:sha(ROOT/('cache-'+fmt)/'manifest.bin') for fmt in ('F16','Q8','Q4')}}
if stage=='after':
    summary=ROOT/'matrix-summary.json'; fixture.secure_file(summary)
    attestation['matrix_sha256']=sha(summary)
    attestation['case_sha256']={}
    for fmt in ('F16','Q8','Q4'):
        path=ROOT/'cases'/(fmt+'.json')
        if os.path.lexists(path):
            fixture.secure_file(path); attestation['case_sha256'][fmt]=sha(path)
        else: attestation['case_sha256'][fmt]=None
name='verification-before-final.json' if stage=='before' else 'verification-after.json'
initial_save(ROOT/name,attestation)
print('Verified original and quantized models, authenticated metadata, synthetic authorities and corpus.')
