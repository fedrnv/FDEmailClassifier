#!/usr/bin/env python3
"""Remove only verified, redundant task-owned GGUF copies after review."""
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
OLD=Path('/root/fdec280-full-v4-20261205')
MODES=('long-baseline','long-small','short-small')
FORMATS=('F16','Q8','Q4')
ROLES={'providers/833_step650/classifier-f16.gguf','providers/1234_step960/classifier-f16.gguf','base/base-f16.gguf'}
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def directory(path):
    m=path.lstat()
    if not stat.S_ISDIR(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('invalid private directory')
def regular(path):
    m=path.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o077 or path.resolve(strict=True)!=path:
        raise RuntimeError('invalid private file')
    return m
def load(path):
    regular(path); return json.loads(path.read_bytes())
def save(path,data,initial=False):
    tmp=path if initial else path.with_suffix('.tmp')
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write((json.dumps(data,sort_keys=True)+'\n').encode('ascii'))
    if not initial: os.replace(tmp,path)
def main():
    os.umask(0o077)
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),BASE,OLD): directory(path)
    helper=BASE/'unit_state.py'; m=helper.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o022 or hashlib.sha256(helper.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!='9511bf00db19da4a1095f5de9b83cd93f908ea20609fa9fae84cebe329f456bc':
        raise RuntimeError('unit-state helper mismatch')
    if os.path.lexists(BASE/'__pycache__'): raise RuntimeError('unexpected bytecode cache')
    sys.path.insert(0,str(BASE)); from unit_state import terminal
    units=['fdec282-case-token-check-v1']
    units += ['fdec282-case-'+mode+'-'+part+fmt for mode in MODES for fmt in FORMATS for part in ('','preflight-')]
    if not all(terminal(unit) for unit in units): raise RuntimeError('comparison units require reconciliation')
    progress=load(BASE/'comparison-progress.json'); aggregate=load(BASE/'comparison-aggregate.json')
    if progress.get('phase')!='complete' or aggregate.get('phase')!='complete': raise RuntimeError('comparison incomplete')
    old_after=load(OLD/'verification-after.json')
    if old_after.get('stage')!='after' or old_after.get('phase')!='complete': raise RuntimeError('baseline verification incomplete')
    inventory=[]; source_hashes={}
    for mode in MODES:
        root=BASE/('compare-'+mode); directory(root)
        after=load(root/'verification-after.json')
        if after.get('stage')!='after' or after.get('phase')!='complete': raise RuntimeError('mode verification incomplete')
        for fmt in FORMATS:
            cache=root/('cache-'+fmt); original=OLD/('cache-'+fmt); directory(cache); directory(original)
            manifest=cache/'manifest.bin'; data=load(manifest)
            if sha(manifest)!=after['manifest_sha256'][fmt] or sha(original/'manifest.bin')!=old_after['manifest_sha256'][fmt]: raise RuntimeError('manifest mismatch')
            entries=[x for x in data['files'] if x['path'] in ROLES]
            if len(entries)!=3 or {x['path'] for x in entries}!=ROLES: raise RuntimeError('unexpected model inventory')
            for entry in entries:
                name=entry['sha256']+'.gguf'; target=cache/name; source=original/name
                a=regular(target); b=regular(source)
                if a.st_nlink!=1 or (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino) or a.st_size!=entry['size'] or b.st_size!=entry['size']:
                    raise RuntimeError('copy identity invalid')
                if source not in source_hashes: source_hashes[source]=sha(source)
                if source_hashes[source]!=entry['sha256'] or sha(target)!=entry['sha256']:
                    raise RuntimeError('model copy mismatch')
                inventory.append({'path':str(target),'source':str(source),'digest':entry['sha256'],
                                  'dev':a.st_dev,'ino':a.st_ino,'size':a.st_size})
    if len(inventory)!=27 or len({x['path'] for x in inventory})!=27: raise RuntimeError('unexpected cleanup count')
    space=os.statvfs(BASE)
    ledger=BASE/'cleanup-copies.json'; state={'phase':'deleting','removed':0,'logical_bytes_removed':0,
                                               'available_before_bytes':space.f_bavail*space.f_frsize,'planned':inventory}
    save(ledger,state,initial=True)
    for item in inventory:
        path=Path(item['path']); m=regular(path)
        source=Path(item['source']); src=regular(source)
        if m.st_nlink!=1 or (m.st_dev,m.st_ino,m.st_size)!=(item['dev'],item['ino'],item['size']) or src.st_size!=item['size']:
            raise RuntimeError('copy changed before deletion')
        if sha(source)!=item['digest'] or sha(path)!=item['digest']: raise RuntimeError('copy identity changed before deletion')
        after=regular(path)
        if (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=(m.st_dev,m.st_ino,m.st_size,m.st_mtime_ns,m.st_ctime_ns):
            raise RuntimeError('copy changed during verification')
        path.unlink(); state['removed']+=1; state['logical_bytes_removed']+=item['size']; save(ledger,state)
    space=os.statvfs(BASE); state['available_after_bytes']=space.f_bavail*space.f_frsize
    state['phase']='complete'; save(ledger,state)
    print('Removed',state['removed'],'verified task-owned model copies; logical bytes:',state['logical_bytes_removed'],
          'observed available-space change:',state['available_after_bytes']-state['available_before_bytes'])
if __name__=='__main__': main()
