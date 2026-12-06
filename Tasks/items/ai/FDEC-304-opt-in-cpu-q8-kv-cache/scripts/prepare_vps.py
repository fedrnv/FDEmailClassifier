#!/usr/bin/env python3
"""Stage a task-scoped source copy for technical CPU tests on the VPS."""
import hashlib
import json
import shlex
import subprocess
from pathlib import Path

HOST = 'root@87.106.11.14'
ROOT = '/root/fdec304-q8kv-20261206'
FILES = (
    'crates/core/Cargo.toml',
    'crates/core/build.rs',
    'crates/core/src/inference/native/CMakeLists.txt',
    'crates/core/src/inference/native/shim.cpp',
    'crates/core/src/inference/native.rs',
    'crates/core/src/inference/native/shared_tests.rs',
    'bindings/python/Cargo.toml',
    'bindings/python/README.md',
)
RECEIVER = r'''
import hashlib,io,os,stat,sys,tarfile
from pathlib import Path
root=Path('/root/fdec304-q8kv-20261206'); parent=Path('/root')
i=parent.lstat()
if not stat.S_ISDIR(i.st_mode) or i.st_uid!=0 or stat.S_IMODE(i.st_mode)&0o077: raise RuntimeError('invalid root')
if os.path.lexists(root): raise RuntimeError('existing attempt requires reconciliation')
root.mkdir(mode=0o700); source=root/'source'; source.mkdir(mode=0o700)
data=sys.stdin.buffer.read(); digest=hashlib.sha256(data).hexdigest()
fd=os.open(root/'source.tar',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as tar:
 for item in tar.getmembers():
  if not (item.isfile() or item.isdir()) or Path(item.name).is_absolute() or '..' in Path(item.name).parts: raise RuntimeError('invalid archive')
 tar.extractall(source,filter='data')
for path in source.rglob('*'):
 info=path.lstat()
 if stat.S_ISDIR(info.st_mode): path.chmod(0o700)
 elif stat.S_ISREG(info.st_mode): path.chmod(0o700 if info.st_mode&0o111 else 0o600)
 else: raise RuntimeError('unsafe archive entry')
print('Protected archive staged:',digest)
'''
VERIFY = r'''
import hashlib,json,os,stat,sys
from pathlib import Path
root=Path('/root/fdec304-q8kv-20261206'); source=root/'source'
items=json.load(sys.stdin)
for name,digest in items.items():
 p=source/name; i=p.lstat()
 if not stat.S_ISREG(i.st_mode) or i.st_uid!=0 or i.st_nlink!=1: raise RuntimeError('invalid source file')
 p.chmod(0o600)
 if hashlib.sha256(p.read_bytes()).hexdigest()!=digest: raise RuntimeError('source transfer mismatch')
fd=os.open(root/'source-overlays.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w',encoding='ascii') as f: json.dump(items,f,sort_keys=True); f.flush(); os.fsync(f.fileno())
print('Protected source overlays verified')
'''


def main():
    head = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    published = subprocess.check_output(['git','rev-parse','origin/main'],text=True).strip()
    if head != published or not head.startswith('5b6a4fc'):
        raise RuntimeError('published task claim changed')
    archive = subprocess.check_output(['git','archive','--format=tar',head])
    subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15',HOST,'python3 -c '+shlex.quote(RECEIVER)],
                   input=archive,check=True,timeout=180)
    identities = {}
    for name in FILES:
        path = Path(name)
        identities[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        subprocess.run(['scp',str(path),HOST+':'+ROOT+'/source/'+name],check=True,timeout=120)
    subprocess.run(['ssh','-o','BatchMode=yes',HOST,'python3 -c '+shlex.quote(VERIFY)],
                   input=json.dumps(identities).encode(),check=True,timeout=120)


if __name__ == '__main__':
    main()
