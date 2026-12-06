#!/usr/bin/env python3
"""Diagnose the retained v2 test build on random fixtures only."""
import hashlib
import json
import os
import types
from pathlib import Path

ROOT = Path('/root/fdec298-context-20261206-v2')
MANIFEST_SHA = '4401420a7b576fb210e266c0978c3e0d120b740de1d4839da77bb0dbbbd128eb'


def load(name, expected):
    path = ROOT/name
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('preflight code changed')
    module = types.ModuleType('fdec298_preflight_'+name.replace('.','_'))
    module.__file__ = str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module


def main():
    os.umask(0o077)
    if os.geteuid() != 0:
        raise RuntimeError('private root required')
    raw = (ROOT/'code-sha256.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise RuntimeError('code manifest changed')
    code = json.loads(raw)
    prep = load('private_prepare.py',code['private_prepare.py'])
    runner = load('private_run.py',code['private_run.py'])
    prep.private(ROOT,True)
    group = prep.previous().load_old().load_old().load_common().isolation('fdec298v2-preflight')
    inputs = prep.verify()
    if json.loads((ROOT/'preparation.json').read_bytes())['inputs'] != inputs:
        raise RuntimeError('preparation changed')
    binaries = list((ROOT/'target-private/release/deps').glob('fdemailclassifier_core-*'))
    binaries = [p for p in binaries if p.is_file() and p.stat().st_mode & 0o111]
    if len(binaries) != 1:
        raise RuntimeError('ambiguous retained test binary')
    binary = binaries[0]
    prep.private(binary)
    binary_sha = prep.sha(binary)
    runner.technical_inputs()
    environment = {'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'}
    environment.update({name:entry[0] for name,entry in runner.TECHNICAL.items()})
    for name,test in (('boundary',runner.TECH),('route',runner.ROUTE_TEST)):
        log = ROOT/('preflight-'+name+'.log')
        command = [str(binary),'--exact',test,'--nocapture','--test-threads=1']
        if name == 'boundary':
            command.insert(3,'--ignored')
        runner.run(command,environment,ROOT,log,600)
        if '1 passed; 0 failed' not in log.read_text(errors='replace'):
            raise RuntimeError('technical test did not execute exactly once')
    runner.technical_inputs()
    if prep.verify() != inputs or prep.sha(binary) != binary_sha:
        raise RuntimeError('preflight inputs changed')
    record = {'schema':'fdec298-preflight/v1','phase':'complete','random_only':True,
              'binary_sha256':binary_sha,'boundary_log_sha256':prep.sha(ROOT/'preflight-boundary.log'),
              'route_log_sha256':prep.sha(ROOT/'preflight-route.log'),'memory_events':runner.events(group)}
    runner.save(ROOT/'preflight.json',record)
    print('Random technical preflight completed.')


if __name__ == '__main__':
    main()
