#!/usr/bin/env python3
"""Check that private test overlays cannot mutate linked source files."""
import hashlib
import os
import runpy
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path('/root/fdec291-private-q8-guard-20261206')
SCRIPT = ROOT/'source/Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts/apply_overlay.py'
SCRIPT_SHA = '27909a42284487ff0b68ecaf0ef096e411debe5eb2d7a81bc7cbc810245a5466'
RELATIVE = Path('crates/core/src/inference/mod.rs')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.version_info[:2] != (3, 13): raise RuntimeError('invalid test environment')
    if sha(SCRIPT) != SCRIPT_SHA: raise RuntimeError('overlay test input changed')
    module = runpy.run_path(str(SCRIPT), run_name='fdec291_overlay_negative')
    module['verify_archive'](ROOT, ROOT/'source')
    tests = ROOT/'overlay-negative-tests'
    tests.mkdir(mode=0o700)
    for kind in ('symlink', 'hardlink'):
        trial = tests/kind
        trial.mkdir(mode=0o700)
        shutil.copytree(ROOT/'source', trial/'source', symlinks=True)
        shutil.copyfile(ROOT/'source.tar', trial/'source.tar')
        (trial/'source.tar').chmod(0o600)
        target = trial/'source'/RELATIVE
        expected = target.read_bytes()
        canary = trial/'canary'
        canary.write_bytes(expected)
        canary.chmod(0o600)
        target.unlink()
        if kind == 'symlink': target.symlink_to(canary)
        else: os.link(canary, target)
        result = subprocess.run([sys.executable,'-I','-B',str(SCRIPT),str(trial)],
                                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
        if result.returncode == 0 or canary.read_bytes() != expected or (trial/'overlay-attestation.json').exists():
            raise RuntimeError('linked source was not safely rejected')
        for path, digest in module['BASE'].items():
            candidate = trial/'source'/path
            if hashlib.sha256(candidate.read_bytes().replace(b'\r\n',b'\n')).hexdigest() != digest:
                raise RuntimeError('source was modified during negative test')
        if stat.S_IMODE(trial.lstat().st_mode) != 0o700: raise RuntimeError('negative workspace is not private')
        print(kind + ' source mutation rejected without modifying canary.')
    print('Private overlay negative controls passed.')

if __name__ == '__main__':
    main()
