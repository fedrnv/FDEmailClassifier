#!/usr/bin/env python3
"""Exercise pre-start gates without allowing any case unit to launch."""
import fcntl
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT=Path('/root/fdec291-private-q8-guard-20261206')
CONTROLLER=ROOT/'controller.py'
PYTHON='/root/fdec267-quantization-20261205/venv/bin/python'

def unit_absent(name):
    state=subprocess.check_output(['/usr/bin/systemctl','show',name+'.service','--property=LoadState','--value'],text=True).strip()
    return state=='not-found'

def invoke(mode):
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'}
    return subprocess.run([PYTHON,'-I','-B',str(CONTROLLER),mode],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)

def main():
    os.umask(0o077)
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13): raise RuntimeError('invalid controller test')
    for mode in ('default','private'):
        if not unit_absent('fdec291-case-'+mode) or any((ROOT/(mode+suffix)).exists() for suffix in ('-case.json','-probe.json','-terminal.json','-start-uncertain.json','-unit.stderr')):
            raise RuntimeError('case already exists')
    result=invoke('private')
    if result.returncode==0 or (ROOT/'private-start-uncertain.json').exists(): raise RuntimeError('private case did not require default proof')
    fd=os.open(ROOT/'case.lock',os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        result=invoke('default')
        if result.returncode==0 or (ROOT/'default-start-uncertain.json').exists(): raise RuntimeError('concurrent case was not blocked')
    finally: os.close(fd)
    marker=ROOT/'default-start-uncertain.json'
    fd=os.open(marker,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,'w') as file: json.dump({'test_only':True},file)
        result=invoke('default')
        if result.returncode==0: raise RuntimeError('unreconciled intent was not blocked')
    finally:
        marker.unlink()
    for mode in ('default','private'):
        if not unit_absent('fdec291-case-'+mode): raise RuntimeError('test unexpectedly started a unit')
    print('PASS: missing default proof, concurrent lock and unreconciled intent prevent case launch.')

if __name__=='__main__':
    main()
