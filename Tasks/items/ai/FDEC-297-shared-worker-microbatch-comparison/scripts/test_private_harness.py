#!/usr/bin/env python3
"""Check diagnostic overlays without private data or a native model."""
import ast
import importlib.util
import sys
from types import SimpleNamespace
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
for path in HERE.glob('*.py'):
    ast.parse(path.read_bytes(), filename=str(path))

spec = importlib.util.spec_from_file_location('checked_prepare', HERE/'private_prepare.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
original_probe = (REPO/'Tasks/items/ai/FDEC-294-private-q8-worker-profile-comparison/scripts/worker_probe.rs').read_bytes()
actual_probe = (HERE/'worker_probe.rs').read_bytes().replace(b'\r\n', b'\n')
if prepare.expected_probe(original_probe) != actual_probe:
    raise SystemExit('worker probe differs from the intended overlay')
original_shim = (REPO/'crates/core/src/inference/native/shim.cpp').read_bytes().replace(b'\r\n', b'\n')
candidate = prepare.expected_shim(original_shim)
if prepare.expected_shim(original_shim.replace(b'\n', b'\r\n')) != candidate:
    raise SystemExit('native diagnostic overlay changed with CRLF source')
for marker in (b'FDEC297 tokenize', b'FDEC297 generation ', b'FDEC297 generation_decode',
               b'FDEC297 security ', b'FDEC297 security_decode'):
    if candidate.count(marker) != 1:
        raise SystemExit('native diagnostic marker missing or duplicated')
for transform in (prepare.expected_probe, prepare.expected_shim):
    try:
        transform(b'unexpected input')
    except RuntimeError:
        pass
    else:
        raise SystemExit('unexpected source was accepted')


class ReachedIsolation(Exception):
    pass


def isolation(name):
    if name not in ('fdec297v2-prepare', 'fdec297v2-build'):
        raise SystemExit('unexpected unit name')
    raise ReachedIsolation


common = SimpleNamespace(isolation=isolation)
old_verifier = SimpleNamespace(load_common=lambda: common)
old_prepare = SimpleNamespace(load_old=lambda: old_verifier)
with mock.patch.object(prepare, 'private'), mock.patch.object(prepare, 'load_old', return_value=old_prepare), \
     mock.patch.object(prepare.os, 'geteuid', return_value=0, create=True), mock.patch.object(sys, 'argv', ['private_prepare.py']):
    try:
        prepare.main()
    except ReachedIsolation:
        pass
    else:
        raise SystemExit('preparation skipped isolation')

spec = importlib.util.spec_from_file_location('checked_run', HERE/'private_run.py')
runner = importlib.util.module_from_spec(spec)
try:
    import resource
except ImportError:
    resource = SimpleNamespace(RLIMIT_CORE=4, setrlimit=lambda *args: None)
with mock.patch.dict(sys.modules, {'resource': resource}):
    spec.loader.exec_module(runner)
fake_prepare = SimpleNamespace(private=lambda *args: None, load_old=lambda: old_prepare)
with mock.patch.object(runner, 'load_prepare', return_value=fake_prepare), \
     mock.patch.object(runner.resource, 'setrlimit'), mock.patch.object(runner.os, 'geteuid', return_value=0, create=True), \
     mock.patch.object(sys, 'argv', ['private_run.py','build']):
    try:
        runner.main()
    except ReachedIsolation:
        pass
    else:
        raise SystemExit('runner skipped isolation')

spec = importlib.util.spec_from_file_location('checked_aggregate', HERE/'aggregate.py')
aggregate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aggregate)
observed = aggregate.native_observations(
    'FDEC297 request index=0\n'
    'FDEC297 generation role=0 status=0 tokens=600 context=2048 max=512 ubatch=512 causal=1\n'
    'FDEC297 generation_decode role=0 status=0\n'
    'FDEC297 security role=2 tokens=700 context=2048 ubatch=2048 causal=0\n'
    'FDEC297 security_decode role=2 status=0\n',1)
if len(observed[0]) != 4 or observed[0][0][1]['tokens'] != 600 or observed[0][2][1]['ubatch'] != 2048:
    raise SystemExit('native role diagnostics were not associated correctly')
try:
    aggregate.native_observations('FDEC297 generation role=0 status=0\n',1)
except RuntimeError:
    pass
else:
    raise SystemExit('unassociated diagnostic was accepted')
for malformed in ('', 'FDEC297 request index=0\nFDEC297 request index=0\n',
                  'FDEC297 request index=1\nFDEC297 request index=0\n',
                  'FDEC297 request index=0\nFDEC297 generation_decode role=0 status=0\n',
                  'FDEC297 request index=0\nFDEC297 security role=2 tokens=1 context=2048 ubatch=512 causal=1\nFDEC297 security role=2 tokens=1 context=2048 ubatch=512 causal=1\n',
                  'FDEC297 request index=0\nFDEC297 security role=0 tokens=1 context=2048 ubatch=512 causal=1\n'):
    try:
        aggregate.native_observations(malformed,1)
    except RuntimeError:
        pass
    else:
        raise SystemExit('invalid marker or role sequence was accepted')
if aggregate.native_outcome('generation', {'status':0,'tokens':1600,'max':512,'context':2048}, None) != 'context_limit':
    raise SystemExit('context limit was not distinguished')
if aggregate.native_outcome('security', {'tokens':-2050}, None) != 'tokenization_limit':
    raise SystemExit('security tokenizer limit was not distinguished')
if aggregate.native_outcome('generation', {'status':0,'tokens':600,'max':512,'context':2048}, 0) != 'decode_succeeded':
    raise SystemExit('successful decode was not distinguished')
print('PASS: syntax, scoped overlays, CRLF, isolation entrypoints and native diagnostic parsing')
