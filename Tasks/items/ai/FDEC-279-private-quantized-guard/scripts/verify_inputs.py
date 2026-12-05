#!/usr/bin/env python3
"""Recheck private model, tokenizer-evidence and fixture bindings."""
import hashlib
import importlib.util
import json
import stat
import subprocess
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
DATA=Path('/root/fdec272-release-20261205')
SOURCE=DATA/'source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py'
SOURCE_SHA='16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7'
PROMPT_SHA='09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c'
DESC_SHA='5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'
INSPECT_SHA='ea0c18e764c5aeaef75416aaf84ff7f0ea57ab61c67b8b0d69af69744f65561f'
TECH_SHA='734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

if sha(SOURCE)!=SOURCE_SHA: raise RuntimeError('trusted fixture verifier changed')
spec=importlib.util.spec_from_file_location('fixture',SOURCE)
fixture=importlib.util.module_from_spec(spec); spec.loader.exec_module(fixture)
values=fixture.identities(); fixture.verify_inputs(values)
inspection=Path('/root/fdec267-quantization-20261205/inspection-v1.json')
fixture.secure_file(inspection)
if sha(inspection)!=INSPECT_SHA: raise RuntimeError('tokenizer inspection changed')
check=json.loads(inspection.read_bytes())
roles={'provider_833':'general','provider_1234':'general','base_encoder':'security'}
entries=[]
for fmt,variant in (('Q8','Q8_0'),('Q4','Q4_K_M')):
    for role,purpose in roles.items():
        baseline=check['roles'][role]['baseline']; candidate=check['roles'][role]['variants'][variant]
        if any(baseline[key]!=candidate[key] for key in ('tokenizer_sha256','architecture','model_config_sha256')):
            raise RuntimeError('tokenizer mismatch')
        entries.append(purpose+' '+values[fmt][role][1])
listing=ROOT/'private-guard.txt'; fixture.secure_file(listing)
if listing.read_text(encoding='ascii').splitlines()!=['fdec-private-guard/v1']+entries:
    # Provisioning groups by role; compare exactly as a set as order is immaterial.
    lines=listing.read_text(encoding='ascii').splitlines()
    if len(lines)!=7 or lines[0]!='fdec-private-guard/v1' or set(lines[1:])!=set(entries):
        raise RuntimeError('private guard identities changed')
original=Path('/root/fdec265-full-smoke-20261205/description.bin'); fixture.secure_file(original)
if sha(original)!=DESC_SHA: raise RuntimeError('original description changed')
original_desc=json.loads(original.read_bytes())
for fmt in ('Q8','Q4'):
    cache=ROOT/('cache-'+fmt)
    manifest=json.loads((cache/'manifest.bin').read_bytes())
    desc=json.loads((cache/'description.bin').read_bytes())
    for role in ('833_step650','1234_step960'):
        if desc['general_providers'][role]['inference_contract_sha256'] != original_desc['general_providers'][role]['inference_contract_sha256']:
            raise RuntimeError('canonical prompt mismatch')
    for row in manifest['files']:
        name=row['path']; role=fixture.PATH_ROLES.get(name)
        path=cache/'description.bin' if name=='classifier.json' else cache/(row['sha256']+Path(name).suffix)
        fixture.secure_file(path)
        if path.stat().st_size!=row['size'] or sha(path)!=row['sha256']:
            raise RuntimeError('fixture file identity mismatch')
        if role and (row['sha256'],row['size']) != (values[fmt][role][1],values[fmt][role][2]):
            raise RuntimeError('model-role binding mismatch')
        if name=='runtime-contract.json' and row['sha256']!=PROMPT_SHA:
            raise RuntimeError('original prompt mismatch')
    base={row['path']:row for row in manifest['files']}
    wrong={row['path']:row for row in json.loads((cache/'manifest-wrong-role.bin').read_bytes())['files']}
    a='providers/833_step650/classifier-f16.gguf'; b='base/base-f16.gguf'
    if (wrong[a]['sha256'],wrong[b]['sha256'])!=(base[b]['sha256'],base[a]['sha256']):
        raise RuntimeError('wrong-role fixture mismatch')
    if fmt=='Q8':
        unknown={row['path']:row for row in json.loads((cache/'manifest-unknown.bin').read_bytes())['files']}
        if unknown[a]['sha256']!=TECH_SHA or sha(cache/(TECH_SHA+'.gguf'))!=TECH_SHA:
            raise RuntimeError('unknown fixture mismatch')
print('Verified originals, quantized variants, tokenizer evidence, private identities and fixture bindings.')
