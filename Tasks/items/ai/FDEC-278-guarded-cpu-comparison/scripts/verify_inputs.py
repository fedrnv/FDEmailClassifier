#!/usr/bin/env python3
"""Verify protected model, prompt, artificial fixture and synthetic inputs."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT=Path('/root/fdec278-cpu-v2-20261205')
DATA=Path('/root/fdec272-release-20261205')
SOURCE=DATA/'source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py'
SOURCE_SHA='16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7'
PROMPT_SHA='09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c'
DESCRIPTION_SHA='5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

if sha(SOURCE)!=SOURCE_SHA: raise RuntimeError('fixture verifier changed')
spec=importlib.util.spec_from_file_location('fixture',SOURCE)
fixture=importlib.util.module_from_spec(spec); spec.loader.exec_module(fixture)
values=fixture.identities(); fixture.verify_inputs(values)
cache=ROOT/'cache'; manifest=json.loads((cache/'manifest.bin').read_bytes())
desc=json.loads((cache/'description.bin').read_bytes())
original=Path('/root/fdec265-full-smoke-20261205/description.bin')
fixture.secure_file(original)
if sha(original)!=DESCRIPTION_SHA: raise RuntimeError('original description mismatch')
old=json.loads(original.read_bytes())
for role in ('833_step650','1234_step960'):
    if desc['general_providers'][role]['inference_contract_sha256'] != old['general_providers'][role]['inference_contract_sha256']:
        raise RuntimeError('canonical prompt mismatch')
for entry in manifest['files']:
    name=entry['path']; role=fixture.PATH_ROLES.get(name)
    if name=='classifier.json':
        path=cache/'description.bin'
    else:
        path=cache/(entry['sha256']+Path(name).suffix)
    fixture.secure_file(path)
    if path.stat().st_size != entry['size'] or sha(path) != entry['sha256']:
        raise RuntimeError('fixture component mismatch')
    if role and (entry['sha256'],entry['size']) != (values['F16'][role][1],values['F16'][role][2]):
        raise RuntimeError('original model binding mismatch')
    if name=='runtime-contract.json' and entry['sha256']!=PROMPT_SHA:
        raise RuntimeError('original prompt binding mismatch')
if sha(ROOT/'inputs.json') != (ROOT/'inputs.sha256').read_text(encoding='ascii').split()[0]:
    raise RuntimeError('synthetic input mismatch')
print('Verified original and derivative model files, prompt, fixture and synthetic inputs.')
