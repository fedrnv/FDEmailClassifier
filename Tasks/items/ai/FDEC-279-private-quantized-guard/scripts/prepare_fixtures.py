#!/usr/bin/env python3
"""Create synthetic manifests for private tokenizer-guard validation."""
import hashlib
import importlib.util
import json
import os
import stat
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
DATA=Path('/root/fdec272-release-20261205')
ORIGINAL=Path('/root/fdec265-full-smoke-20261205')
SOURCE=DATA/'source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py'
SOURCE_SHA='16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7'
PROMPT_SHA='09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c'
DESC_SHA='5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'
TECH_SHA='734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

os.umask(0o077)
if os.geteuid()!=0 or stat.S_IMODE(ROOT.stat().st_mode)!=0o700:
    raise RuntimeError('private root required')
if sha(SOURCE)!=SOURCE_SHA: raise RuntimeError('fixture authority source changed')
spec=importlib.util.spec_from_file_location('fixture',SOURCE)
fixture=importlib.util.module_from_spec(spec); spec.loader.exec_module(fixture)
original_description=ORIGINAL/'description.bin'; prompt=ORIGINAL/'cache'/(PROMPT_SHA+'.json')
fixture.secure_file(original_description); fixture.secure_file(prompt)
if sha(original_description)!=DESC_SHA or sha(prompt)!=PROMPT_SHA:
    raise RuntimeError('original prompt identity mismatch')
original=json.loads(original_description.read_bytes())
for fmt in ('Q8','Q4'):
    base=DATA/('cache-'+fmt)
    manifest=json.loads((base/'manifest.bin').read_bytes())
    description=json.loads((base/'description.bin').read_bytes())
    for key,provider in description['general_providers'].items():
        provider['inference_contract_sha256']=original['general_providers'][key]['inference_contract_sha256']
    desc=fixture.encoded(description); desc_hash=hashlib.sha256(desc).hexdigest()
    root=ROOT/('cache-'+fmt); root.mkdir(mode=0o700)
    for entry in manifest['files']:
        name=entry['path']
        if name=='classifier.json':
            entry['sha256'],entry['size']=desc_hash,len(desc)
            continue
        if name=='runtime-contract.json':
            entry['sha256'],entry['size']=PROMPT_SHA,prompt.stat().st_size
            source=prompt
        else:
            source=base/(entry['sha256']+Path(name).suffix)
        target=root/(entry['sha256']+Path(name).suffix)
        if not target.exists(): os.link(source,target,follow_symlinks=False)
    raw=fixture.encoded(manifest)
    (root/'manifest.bin').write_bytes(raw); (root/'description.bin').write_bytes(desc)
    (root/'authority.json').write_bytes(fixture.encoded(fixture.authority(raw,desc)))
    # Reverse provider and encoder identities without touching private sources;
    # the private guard must reject their intentionally wrong purposes.
    swap=json.loads(raw); by_path={row['path']:row for row in swap['files']}
    a=by_path['providers/833_step650/classifier-f16.gguf']; b=by_path['base/base-f16.gguf']
    a['sha256'],b['sha256']=b['sha256'],a['sha256']; a['size'],b['size']=b['size'],a['size']
    swapped=fixture.encoded(swap)
    (root/'manifest-wrong-role.bin').write_bytes(swapped)
    (root/'authority-wrong-role.json').write_bytes(fixture.encoded(fixture.authority(swapped,desc)))
    if fmt=='Q8':
        tech=DATA/'cache-TECH'/(TECH_SHA+'.gguf')
        if sha(tech)!=TECH_SHA or tech.stat().st_size!=15676512:
            raise RuntimeError('technical fixture identity mismatch')
        os.link(tech,root/(TECH_SHA+'.gguf'),follow_symlinks=False)
        unknown=json.loads(raw)
        row=next(row for row in unknown['files'] if row['path']=='providers/833_step650/classifier-f16.gguf')
        row['sha256'],row['size']=TECH_SHA,15676512
        raw_unknown=fixture.encoded(unknown)
        (root/'manifest-unknown.bin').write_bytes(raw_unknown)
        (root/'authority-unknown.json').write_bytes(fixture.encoded(fixture.authority(raw_unknown,desc)))
print('Prepared protected synthetic manifests for exact, wrong-role and unknown inputs.')
