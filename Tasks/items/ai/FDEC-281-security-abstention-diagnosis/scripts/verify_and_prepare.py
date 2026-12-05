#!/usr/bin/env python3
"""Bind retained invented cases to sealed low-level diagnostic inputs."""
import hashlib
import json
import os
import resource
import stat
import subprocess
import sys
import types
from pathlib import Path

ROOT=Path('/root/fdec281-security-20261205')
OLD=Path('/root/fdec280-full-v4-20261205')
PRIVATE=Path('/root/fdec279-private-v3-20261205')
VERIFIER=Path('/root/fdec272-release-20261205/source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py')
VERIFIER_SHA='16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7'
WRAPPER_SHA='f9ce121a4499f6d039333d761c428a3a52c40c6a999af0e8e9bc7bf9fec319ab'
FORMATS=('F16','Q8','Q4')

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def private_file(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077: raise RuntimeError('invalid private input')

def directory(path):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('invalid private directory')

def read(path):
    private_file(path)
    return json.loads(path.read_bytes())

def write(path,value):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write(value)

def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if os.geteuid()!=0 or sys.argv[1:] not in (['--before'],['--after']): raise RuntimeError('invalid invocation')
    stage=sys.argv[1][2:]
    for path in (Path('/root'),ROOT,ROOT/'cases',OLD,OLD/'cases',PRIVATE,PRIVATE/'pkg-private',PRIVATE/'pkg-private/fdemailclassifier'):
        directory(path)
    if os.path.lexists(PRIVATE/'pkg-private/fdemailclassifier/__pycache__'): raise RuntimeError('unexpected bytecode cache')
    source=VERIFIER.read_bytes()
    if hashlib.sha256(source).hexdigest()!=VERIFIER_SHA: raise RuntimeError('verifier identity mismatch')
    fixture=types.ModuleType('fixture'); exec(compile(source,str(VERIFIER),'exec'),fixture.__dict__)
    values=fixture.identities(); fixture.verify_inputs(values)
    before=read(OLD/'verification-before-final.json'); after=read(OLD/'verification-after.json')
    if before.get('stage')!='before' or after.get('stage')!='after' or before.get('phase')!='complete' or after.get('phase')!='complete':
        raise RuntimeError('old verification incomplete')
    keys=('corpus_sha256','runtime_sha256','wrapper_raw_sha256','wrapper_normalized_sha256','manifest_sha256')
    if any(before.get(k)!=after.get(k) for k in keys): raise RuntimeError('old verification differs')
    corpus=OLD/'corpus.json'; summary=OLD/'matrix-summary.json'
    data=read(corpus); matrix=read(summary)
    if sha(corpus)!=before['corpus_sha256'] or sha(summary)!=after['matrix_sha256'] or matrix.get('phase')!='complete':
        raise RuntimeError('retained input mismatch')
    rows=data['rows']
    if data.get('source')!='newly_invented' or data.get('schema')!='fdec-artificial-safety-smoke/v1' or len(rows)!=24 or [r.get('index') for r in rows]!=list(range(24)) or any(sum(r.get('group')==g for r in rows)!=8 for g in ('phishing','spam','ordinary')):
        raise RuntimeError('invented corpus mismatch')
    wrapper=PRIVATE/'pkg-private/fdemailclassifier/__init__.py'; extension=PRIVATE/'pkg-private/fdemailclassifier/_native.so'
    for path in (wrapper,extension): private_file(path)
    if sha(wrapper)!=before['wrapper_raw_sha256'] or hashlib.sha256(wrapper.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=WRAPPER_SHA or sha(extension)!=before['runtime_sha256']:
        raise RuntimeError('runtime mismatch')
    for fmt in FORMATS:
        case=OLD/'cases'/(fmt+'.json'); result=read(case)
        manifest=OLD/('cache-'+fmt)/'manifest.bin'; private_file(manifest)
        if sha(case)!=after['case_sha256'][fmt] or sha(manifest)!=before['manifest_sha256'][fmt] or result.get('phase')!='complete' or result.get('format')!=fmt or result.get('corpus_sha256')!=before['corpus_sha256']:
            raise RuntimeError('retained case mismatch')
        obs=result.get('observations',[])
        if len(obs)!=24 or any(o.get('index')!=i or o.get('group')!=rows[i]['group'] or o.get('outcome')!='schema_valid' for i,o in enumerate(obs)):
            raise RuntimeError('retained observations mismatch')
        entries={r['path']:r for r in json.loads(manifest.read_bytes())['files']}
        for name in ('security/spam/model.safetensors','security/phishing/model.safetensors','security/spam/calibration.json','security/phishing/calibration.json'):
            entry=entries[name]; path=manifest.parent/(entry['sha256']+Path(name).suffix); private_file(path)
            if path.stat().st_size!=entry['size'] or sha(path)!=entry['sha256']: raise RuntimeError('security component mismatch')
    helper=ROOT/'prepare_corpus.py'; private_file(helper)
    subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',
                    '/root/fdec267-quantization-20261205/venv/bin/python','-I','-B',str(helper),'--'+stage],
                   stdin=subprocess.DEVNULL,check=True)
    corpus_path=ROOT/'corpus.bin'; private_file(corpus_path); private_file(ROOT/'corpus.sha256')
    digest=sha(corpus_path)
    if (ROOT/'corpus.sha256').read_text(encoding='ascii').strip()!=digest: raise RuntimeError('diagnostic corpus sidecar changed')
    attestation={'stage':stage,'phase':'complete','corpus_sha256':before['corpus_sha256'],'binary_corpus_sha256':digest,
                 'case_sha256':after['case_sha256'],'manifest_sha256':before['manifest_sha256'],
                 'runtime_sha256':before['runtime_sha256'],'wrapper_sha256':before['wrapper_raw_sha256']}
    write(ROOT/('verified-'+stage+'.json'),(json.dumps(attestation,sort_keys=True)+'\n').encode('ascii'))
    print('Verified retained synthetic inputs, original/derived identities and canonical diagnostic corpus.')

if __name__=='__main__': main()
