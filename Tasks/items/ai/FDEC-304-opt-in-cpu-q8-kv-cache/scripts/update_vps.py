#!/usr/bin/env python3
"""Update only this task's staged source after a reviewed candidate change."""
import hashlib
import json
import shlex
import subprocess
from pathlib import Path
import prepare_vps

HOST = prepare_vps.HOST
ROOT = prepare_vps.ROOT
CHECK = r'''
import json,os,stat,sys
from pathlib import Path
root=Path('/root/fdec304-q8kv-20261206'); source=root/'source'
for p in (root,source):
 i=p.lstat()
 if not stat.S_ISDIR(i.st_mode) or i.st_uid!=0 or stat.S_IMODE(i.st_mode)&0o077: raise RuntimeError('invalid private source')
if not (root/'source-overlays.json').is_file() or os.path.lexists(root/'source-overlays-v2.json') or os.path.lexists(root/'target'):
 raise RuntimeError('staging state needs reconciliation')
print('Protected source update permitted')
'''


def main():
    head = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    remote = subprocess.check_output(['git','rev-parse','origin/main'],text=True).strip()
    if head != remote or not head.startswith('5b6a4fc'):
        raise RuntimeError('published task claim changed')
    subprocess.run(['ssh','-o','BatchMode=yes',HOST,'python3 -c '+shlex.quote(CHECK)],check=True,timeout=60)
    identities = {}
    for name in prepare_vps.FILES:
        path = Path(name)
        identities[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        subprocess.run(['scp',str(path),HOST+':'+ROOT+'/source/'+name],check=True,timeout=120)
    verify = prepare_vps.VERIFY.replace("root/'source-overlays.json'", "root/'source-overlays-v2.json'")
    subprocess.run(['ssh','-o','BatchMode=yes',HOST,'python3 -c '+shlex.quote(verify)],
                   input=json.dumps(identities).encode(),check=True,timeout=120)


if __name__ == '__main__':
    main()
