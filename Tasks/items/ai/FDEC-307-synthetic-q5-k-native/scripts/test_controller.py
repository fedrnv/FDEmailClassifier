#!/usr/bin/env python3
"""Exercise uncertain-finish recovery and old-proof rejection without systemd."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('native_controller',here/'native_controller.py')
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
good_state = dict(zip(c.FIELDS,('loaded','active','exited','success','1','0','')))
absent = dict(zip(c.FIELDS,('not-found','inactive','dead','success','0','0','')))


def write(path, value):
    path.write_text(json.dumps(value),encoding='utf-8')


def run_case(root, action, mode, state):
    c.ROOT=root; c.private=lambda *a,**k: None; c.pinned=lambda: None
    c.show=lambda unit: good_state if unit == 'fdec307-fixture-v2' else state
    c.fcntl.flock=lambda *a: None
    old=sys.argv; sys.argv=['controller',action,mode]
    try:
        with contextlib.redirect_stdout(io.StringIO()): c.main()
    finally: sys.argv=old


with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); result=root/'default-result.json'
    data={'phase':'complete','mode':'default','runner':c.RUNNER_SHA,'source_manifest':c.SOURCE_SHA,'fixture_manifest':c.FIXTURE_SHA}
    write(result,data)
    proof={'phase':'complete','mode':'default','unit':'fdec307-default','state':good_state,'result_sha256':c.sha(result)}
    write(root/'default-terminal.json',proof); write(root/'default-start-uncertain.json',{'unit':'fdec307-default'})
    run_case(root,'finish','default',absent)
    assert not (root/'default-start-uncertain.json').exists()
    # A saved proof with a changed result cannot clear an uncertain intent.
    write(root/'default-start-uncertain.json',{'unit':'fdec307-default'})
    data['runner']='0'*64; write(result,data)
    try: run_case(root,'finish','default',absent)
    except RuntimeError as exc: assert str(exc) == 'saved terminal proof invalid'
    else: raise AssertionError('changed saved result accepted')
    assert (root/'default-start-uncertain.json').exists()
    # A previous terminal proof cannot authorize a different runner.
    proof['result_sha256']=c.sha(result); write(root/'default-terminal.json',proof)
    (root/'default-start-uncertain.json').unlink()
    try: run_case(root,'start','qualified',absent)
    except RuntimeError as exc: assert str(exc) == 'prior proof invalid'
    else: raise AssertionError('old runner accepted')
print('PASS: saved-finish reconciliation and prior-runner mismatch')
