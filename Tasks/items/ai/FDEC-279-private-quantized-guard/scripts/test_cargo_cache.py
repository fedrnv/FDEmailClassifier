#!/usr/bin/env python3
"""Exercise Cargo cache rechecks using synthetic guard identities only."""
import os
import subprocess
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
TARGET=ROOT/'target'
LIST=ROOT/'cache-check-list.txt'
source=ROOT/'source/bindings/python'
os.umask(0o077)
valid=b'fdec-private-guard/v1\ngeneral '+b'e'*64+b'\n'
invalid=valid.replace(b'e'*64,b'g'+b'e'*63)
with LIST.open('xb') as f: f.write(valid)
env=os.environ.copy(); env['FDEC_PRIVATE_GUARD_FILE']=str(LIST)
command=['cargo','build','--offline','--locked','--release','--features','native-cpu-avx2','-j2']

def run(expected_error=None, environment=None):
    p=subprocess.run(command,cwd=source,env=environment or env,stdin=subprocess.DEVNULL,
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900,check=False)
    if expected_error is None:
        if p.returncode!=0: raise RuntimeError('cache test build failed unexpectedly')
    elif p.returncode==0 or expected_error.encode() not in p.stderr:
        raise RuntimeError('cached invalid input was not rejected')
    if b'e'*64 in p.stdout or b'e'*64 in p.stderr: raise RuntimeError('build output exposed identity')

try:
    run(); original=LIST.stat(); preserved=(original.st_atime_ns,original.st_mtime_ns)
    LIST.chmod(0o644); os.utime(LIST,ns=preserved)
    run('owner-only regular file')
    LIST.chmod(0o600); os.utime(LIST,ns=preserved); run()
    LIST.write_bytes(invalid); os.utime(LIST,ns=preserved)
    run('invalid private guard input')
    LIST.write_bytes(valid); os.utime(LIST,ns=preserved); run()
    TARGET.chmod(0o755)
    run('owner-only target directory')
    TARGET.chmod(0o700)
    run()
    default_env=env.copy(); default_env.pop('FDEC_PRIVATE_GUARD_FILE')
    run(environment=default_env)
    binary=(TARGET/'release/lib_native.so').read_bytes()
    private_lines=(ROOT/'private-guard.txt').read_text(encoding='ascii').splitlines()[1:]
    if any(line.split(' ')[1].encode('ascii') in binary for line in private_lines) or b'e'*64 in binary:
        raise RuntimeError('private identity remained in default artifact')
finally:
    TARGET.chmod(0o700)
    LIST.chmod(0o600)
print('PASS: cached chmod, same-mtime replacement, target permissions and opt-out were rechecked.')
