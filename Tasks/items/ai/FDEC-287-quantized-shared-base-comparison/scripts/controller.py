#!/usr/bin/env python3
"""Reconcile six isolated cases; do not print protected inputs or outputs."""
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path('/root/fdec287-shared-quantized-20261206')
LEGACY = Path('/root/fdec283-adapter-20261206')
PYTHON = '/root/fdec267-quantization-20261205/venv/bin/python'
COMMON_SHA = 'd485aa7c0f71526fbd2785023c903205af73f4dabab1c0c0a52c5b65d458de34'
AGGREGATE_SHA = '9692a31d0749f5ab2bd162fd9be0b875bbe6b09e194899dae8f7ea51fff7b81c'
BUILD_VERIFY_SHA = '02671cea191c370876e4fba78254f546bd312133bd440fcd5eae9c0f5b524014'
MODES = ('tech-f16-v2','tech-q8-v2','tech-q4-v2','f16','q8','q4')


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source,'sha256').hexdigest()


def checked(path, expected=None, private=False):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & (0o077 if private else 0o022) or path.resolve(strict=True) != path:
        raise RuntimeError('invalid controller input')
    digest = sha(path)
    if expected is not None and digest != expected:
        raise RuntimeError('controller input changed')
    return digest


def module(name, path, expected):
    checked(path, expected)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as source:
        data = source.read(1024*1024+1)
    if len(data) > 1024*1024 or hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('checked source changed')
    result = types.ModuleType(name); result.__file__ = str(path)
    exec(compile(data,str(path),'exec'),result.__dict__)
    return result


def save(path, data, replace=False):
    target = path.with_suffix('.tmp') if replace else path
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd,'w',encoding='ascii') as out:
        json.dump(data,out,sort_keys=True,separators=(',',':')); out.flush(); os.fsync(out.fileno())
    if replace:
        os.replace(target,path)


def show(unit):
    names = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')
    cmd = ['/usr/bin/systemctl','show',unit+'.service','--no-pager'] + ['--property='+name for name in names]
    result = subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                            text=True,timeout=30,check=False)
    if result.returncode != 0:
        raise RuntimeError('unit status unavailable')
    fields = {}
    for line in result.stdout.splitlines():
        key, sep, value = line.partition('=')
        if not sep or key in fields: raise RuntimeError('ambiguous unit status')
        fields[key] = value
    if set(fields) != set(names): raise RuntimeError('incomplete unit status')
    return fields


def terminal(unit, state):
    if (state['LoadState'],state['ActiveState'],state['SubState'],state['Result'],
        state['ExecMainCode'],state['ExecMainStatus']) != ('loaded','active','exited','success','1','0'):
        return False
    expected = '/system.slice/'+unit+'.service'
    if state['ControlGroup'] not in ('',expected): return False
    group = Path('/sys/fs/cgroup')/expected.lstrip('/')
    if group.exists():
        values = dict(line.split() for line in (group/'cgroup.events').read_text(encoding='ascii').splitlines())
        if values.get('populated') != '0': return False
    return True


def preflight_result(parser, path):
    result = parser.parse_binary(path.read_bytes())
    if any(row['code'] != 0 for row in result['records']) or not parser.security_diff(result['first'],result['last'],32).get('within_0_002'):
        raise RuntimeError('technical case failed')
    for role in (0,1):
        first = result['records'][role]
        for repeat in (r for r in result['records'][48:] if r['role'] == role):
            if (first['code'],first['ended'],first['raw']) != (repeat['code'],repeat['ended'],repeat['raw']):
                raise RuntimeError('technical repeat failed')


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or len(sys.argv) != 2 or not re.fullmatch('[0-9a-f]{64}',sys.argv[1]):
        raise RuntimeError('invalid controller invocation')
    for path in (Path('/root'),ROOT):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid private controller directory')
    runner, common, own = ROOT/'run_case.py', ROOT/'common.py', Path(__file__)
    expected_runner = sys.argv[1]
    own_sha = checked(own, private=True)
    checked(runner, expected_runner, private=True); checked(common, COMMON_SHA, private=True)
    parser = module('fdec283_aggregate', LEGACY/'aggregate.py', AGGREGATE_SHA)
    verifier = LEGACY/'build_probe.py'; checked(verifier, BUILD_VERIFY_SHA)
    state_path = ROOT/'matrix-v1.json'
    if os.path.lexists(state_path): raise RuntimeError('matrix already attempted')
    state = {'phase':'running','real_mail':False,'runner_sha256':expected_runner,'controller_sha256':own_sha,'cases':[]}
    save(state_path,state)
    def update(): save(state_path,state,replace=True)
    for name in MODES:
        checked(runner,expected_runner,private=True); checked(common,COMMON_SHA,private=True); checked(own,own_sha,private=True)
        checked(verifier,BUILD_VERIFY_SHA)
        verified = subprocess.run(['/usr/bin/python3','-I','-B',str(verifier),'verify'],stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=180,check=False)
        if verified.returncode != 0: state['phase']='probe_precheck_failed'; update(); return 1
        unit = 'fdec287-case-v1-'+name
        if show(unit)['LoadState'] != 'not-found': raise RuntimeError('case unit exists')
        paths = [ROOT/(name+suffix) for suffix in ('.json','.bin','.stderr','-unit.stderr','-terminal.json')]
        if any(os.path.lexists(path) for path in paths): raise RuntimeError('case output exists')
        entry = {'mode':name,'unit':unit,'phase':'starting'}; state['cases'].append(entry); update()
        command = ['/usr/bin/systemd-run','--unit='+unit,
                   '--property=RemainAfterExit=yes','--property=MemoryMax=9663676416','--property=MemorySwapMax=0',
                   '--property=CPUQuota=200%','--property=TasksMax=128','--property=RuntimeMaxSec=3400',
                   '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
                   '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),
                   '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes','--property=LimitCORE=0',
                   '--property=UMask=0077','--property=StandardInput=null','--property=StandardOutput=null',
                   '--property=StandardError=file:'+str(ROOT/(name+'-unit.stderr')),
                   '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','OPENBLAS_NUM_THREADS=1',
                   'OMP_NUM_THREADS=2',PYTHON,'-I','-B',str(runner),name]
        launched = subprocess.run(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
        if launched.returncode != 0:
            entry['phase']='launch_outcome_reconcile'; state['phase']='stopped'; update(); return 1
        entry['phase']='running'; update(); print(name+' started',flush=True)
        deadline = time.monotonic()+3450; last_notice = time.monotonic()
        while True:
            current = show(unit)
            if terminal(unit,current): break
            if current['ActiveState'] in ('failed','inactive') and current['LoadState'] == 'loaded':
                entry['phase']='failed'; entry['unit_status']=current; state['phase']='stopped'; update(); return 1
            if time.monotonic() >= deadline:
                entry['phase']='timeout_reconciliation_required'; state['phase']='stopped'; update(); return 1
            if time.monotonic()-last_notice >= 30:
                print(name+' running',flush=True); last_notice=time.monotonic()
            time.sleep(2)
        report, data = paths[0],paths[1]
        checked(report,private=True); checked(data,private=True)
        record = json.loads(report.read_bytes())
        if (record.get('phase') != 'complete' or record.get('mode') != name or record.get('unit') != unit
                or record.get('runner_sha256') != expected_runner or record.get('output_sha256') != sha(data)):
            entry['phase']='bad_report'; state['phase']='stopped'; update(); return 1
        if name.startswith('tech-'): preflight_result(parser,data)
        checked(runner,expected_runner,private=True); checked(common,COMMON_SHA,private=True); checked(own,own_sha,private=True)
        checked(verifier,BUILD_VERIFY_SHA)
        verified = subprocess.run(['/usr/bin/python3','-I','-B',str(verifier),'verify'],stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=180,check=False)
        if verified.returncode != 0: entry['phase']='probe_postcheck_failed'; state['phase']='stopped'; update(); return 1
        proof = {'phase':'complete','unit':unit,'status':current,'controller_sha256':own_sha,
                 'runner_sha256':expected_runner,'report_sha256':sha(report),'output_sha256':sha(data)}
        save(paths[4],proof)
        entry['phase']='complete'; entry['terminal_sha256']=sha(paths[4]); update()
        print(name+' completed',flush=True)
    state['phase']='complete'; update()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
