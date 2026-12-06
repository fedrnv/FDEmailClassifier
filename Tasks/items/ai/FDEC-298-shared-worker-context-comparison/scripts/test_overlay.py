#!/usr/bin/env python3
"""Check diagnostic transformations without accessing protected inputs."""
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
spec = importlib.util.spec_from_file_location('checked_overlay', HERE/'overlay.py')
overlay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlay)
probe = (REPO/'Tasks/items/ai/FDEC-297-shared-worker-microbatch-comparison/scripts/worker_probe.rs').read_bytes()
route = (REPO/'crates/core/src/runtime/selected/shared.rs').read_bytes()
route_addition = (HERE/'route_probe.rs').read_bytes()
boundary = (HERE/'boundary_probe.rs').read_bytes()
tests = (REPO/'crates/core/src/inference/tests.rs').read_bytes()
shim = (REPO/'crates/core/src/inference/native/shim.cpp').read_bytes()
for transform, source in ((overlay.probe,probe),(lambda data: overlay.route(data,route_addition),route)):
    normalized = source.replace(b'\r\n',b'\n')
    candidate = transform(normalized)
    if transform(normalized.replace(b'\n',b'\r\n')) != candidate:
        raise SystemExit('overlay depends on source line endings')
    try:
        transform(b'unexpected source')
    except RuntimeError:
        pass
    else:
        raise SystemExit('unexpected source was accepted')
if overlay.boundary(tests,boundary).count(b'fn fdec298_context_boundaries()') != 1:
    raise SystemExit('boundary test missing')
if overlay.guard(shim).count(b'FDEC298 guard role=') != 1:
    raise SystemExit('guard diagnostic missing')
candidate = overlay.route(route,route_addition)
if candidate.count(b'FDEC298 general role=') != 2 or candidate.count(b'FDEC298 security status=') != 1:
    raise SystemExit('route diagnostics missing')
if candidate.count(b'#[cfg(test)]') < 4:
    raise SystemExit('test-only route diagnostics not fenced')


class ReachedIsolation(Exception):
    pass


def isolation(name):
    if name not in ('fdec298v3-prepare','fdec298v3-build'):
        raise SystemExit('unexpected unit name')
    raise ReachedIsolation


common = SimpleNamespace(isolation=isolation)
prior291 = SimpleNamespace(load_common=lambda: common)
prior294 = SimpleNamespace(load_old=lambda: prior291)
prior297 = SimpleNamespace(load_old=lambda: prior294)
spec = importlib.util.spec_from_file_location('checked_prepare',HERE/'private_prepare.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
with mock.patch.object(prepare,'private'), mock.patch.object(prepare,'previous',return_value=prior297), \
     mock.patch.object(prepare.os,'geteuid',return_value=0,create=True), mock.patch.object(sys,'argv',['private_prepare.py']):
    try:
        prepare.main()
    except ReachedIsolation:
        pass
    else:
        raise SystemExit('preparation skipped isolation')
try:
    import resource
except ImportError:
    resource = SimpleNamespace(RLIMIT_CORE=4,setrlimit=lambda *args: None)
spec = importlib.util.spec_from_file_location('checked_run',HERE/'private_run.py')
runner = importlib.util.module_from_spec(spec)
with mock.patch.dict(sys.modules,{'resource':resource}):
    spec.loader.exec_module(runner)
fake = SimpleNamespace(private=lambda *args: None,previous=lambda: prior297)
with mock.patch.object(runner,'load_prepare',return_value=fake), mock.patch.object(runner.resource,'setrlimit'), \
     mock.patch.object(runner.os,'geteuid',return_value=0,create=True), mock.patch.object(sys,'argv',['private_run.py','build']):
    try:
        runner.main()
    except ReachedIsolation:
        pass
    else:
        raise SystemExit('runner skipped isolation')
spec = importlib.util.spec_from_file_location('checked_aggregate',HERE/'aggregate.py')
aggregate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aggregate)
trace = ('FDEC297 request index=0\n'
         'FDEC298 guard role=0 general=1 call=0 tokens=769 capacity=1280\n'
         'FDEC298 general role=0 origin=SafeFallback status=Unknown attempts=1\n'
         'FDEC298 general role=1 origin=UncalibratedModel status=Classified attempts=1\n'
         'FDEC298 security status=ok\n')
routes = aggregate.route_observations(trace,1,1280)
if aggregate.route_kind(routes[0]) != 'second_only' or routes[0]['security'] != 'ok':
    raise SystemExit('fallback or security route was not recorded')
if routes[0]['guard'][0]['tokens'] != 769:
    raise SystemExit('guard token count was not recorded')
overflow = aggregate.route_observations(
    'FDEC297 request index=0\n'
    'FDEC298 guard role=0 general=1 call=0 tokens=-1449 capacity=1280\n'
    'FDEC298 general role=0 origin=Error status=InputTooLong attempts=0\n',1,1280)
if overflow[0]['guard'][0]['tokens'] >= 0 or aggregate.route_kind(overflow[0]) != 'provider_error':
    raise SystemExit('guard context overflow was not recorded')
for malformed in ('', trace+trace, 'FDEC298 security status=ok\n',
                  'FDEC297 request index=0\nFDEC298 guard corrupt\n',
                  'FDEC297 request index=0\nFDEC298 general role=2 origin=Error status=Error attempts=0\n'):
    try:
        aggregate.route_observations(malformed,1,1280)
    except RuntimeError:
        pass
    else:
        raise SystemExit('invalid route diagnostic was accepted')
print('PASS: syntax, scoped overlays, CRLF, isolation entrypoints and route parsing')
