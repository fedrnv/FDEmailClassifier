#!/usr/bin/env python3
"""Provision exact private guard pairs from checked FDEC-267 evidence."""
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
PROGRESS=Path('/root/fdec267-quantization-20261205/progress-quantize-v1.json')
INSPECTION=Path('/root/fdec267-quantization-20261205/inspection-v1.json')
PROGRESS_SHA='0598e7ce089a762d0c19658f4d4d0a2bc218458fb08b85b5cc2bc1d75bcac82e'
INSPECTION_SHA='ea0c18e764c5aeaef75416aaf84ff7f0ea57ab61c67b8b0d69af69744f65561f'

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def secure(path, directory=False):
    info=path.lstat()
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode)&0o077 or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise RuntimeError('private input permissions invalid')

os.umask(0o077)
secure(ROOT,True); secure(PROGRESS); secure(INSPECTION)
if sha(PROGRESS)!=PROGRESS_SHA or sha(INSPECTION)!=INSPECTION_SHA:
    raise RuntimeError('conversion evidence changed')
subprocess.run(['/usr/bin/python3','-B','/root/fdec277-profile-v2-20261205/verify_inputs.py'],
               stdin=subprocess.DEVNULL,check=True)
progress=json.loads(PROGRESS.read_bytes()); inspection=json.loads(INSPECTION.read_bytes())
if progress.get('phase')!='complete' or inspection.get('phase')!='complete' or progress.get('real_mail') is not False or progress.get('pruning') is not False:
    raise RuntimeError('conversion scope mismatch')
roles={'provider_833':'general','provider_1234':'general','base_encoder':'security'}
entries=[]
for role,purpose in roles.items():
    checked=inspection['roles'][role]
    for variant in ('Q8_0','Q4_K_M'):
        candidate=checked['variants'][variant]; original=checked['baseline']
        if any(candidate[key]!=original[key] for key in ('tokenizer_sha256','architecture','model_config_sha256')):
            raise RuntimeError('tokenizer or model metadata changed')
        matches=[row for row in progress['runs'] if row['role']==role and row['format']==variant]
        if len(matches)!=1: raise RuntimeError('derivative identity missing')
        digest=matches[0]['sha256']
        if len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
            raise RuntimeError('invalid derivative identity')
        entries.append(purpose+' '+digest)
if len(entries)!=6 or len({entry.split()[1] for entry in entries})!=6:
    raise RuntimeError('ambiguous derivative identities')
out=ROOT/'private-guard.txt'
with out.open('x',encoding='ascii') as f:
    f.write('fdec-private-guard/v1\n'+'\n'.join(entries)+'\n')
print('Provisioned six exact private role identities after tokenizer comparison.')
