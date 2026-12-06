#!/usr/bin/env python3
"""Exercise phase-aware recounting without protected inputs."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('aggregate', HERE/'aggregate.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def successful(context):
    lines = []
    for role in (0,1):
        lines += [f'FDEC305 guard role={role} general=1 tokens=70 capacity={context}',
                  f'FDEC305 guard role={role} general=1 tokens=50 capacity={context}',
                  f'FDEC305 generation role={role} tokens=70 context={context} reserve=512',
                  f'FDEC305 decode role={role} kind=general status=0',
                  f'FDEC305 role={role} kind=general outcome=UncalibratedModel status=Classified attempts=1']
    lines += [f'FDEC305 guard role=2 general=0 tokens=30 capacity={context}',
              f'FDEC305 decode role=2 kind=security status=0 tokens=30 context={context}',
              'FDEC305 role=2 kind=security outcome=ok']
    return '\n'.join(lines)+'\n'

fixed = 'FDEC305 request index=0\nFDEC305 phase=first_begin context=2048\n'+successful(2048)+'FDEC305 phase=first_end context=2048 context_error=false\n'
trace = m.records(fixed,[0])[0]
assert m.check_result_trace('q8-short',{'outcome':'schema_valid','native_decode_calls':2},trace) == ['first_begin','first_end']
m.check_technical(fixed,{'outcome':'schema_valid','native_decode_calls':2})
try:
    m.check_technical(fixed.replace('FDEC305 decode role=1 kind=general status=0\n',''),{'outcome':'error','native_decode_calls':1})
except (RuntimeError, ValueError, KeyError):
    pass
else:
    raise AssertionError('technical preflight accepted a missing provider decode')
for broken in (fixed.replace('FDEC305 decode role=2 kind=security status=0 tokens=30 context=2048\n',''),
               fixed.replace('FDEC305 phase=first_end context=2048 context_error=false\n','')):
    try:
        parsed=m.records(broken,[0])[0]
        m.check_result_trace('q8-short',{'outcome':'schema_valid','native_decode_calls':2},parsed)
    except (ValueError,RuntimeError,KeyError):
        pass
    else:
        raise AssertionError('malformed telemetry accepted')
cache = [f'FDEC305 cache role={i} flags=7 ubatch=512' for i in range(3)]
assert len(m.cache_records(cache,'q8')) == 3
assert len(m.cache_records(('test probe ... \n'+'\n'.join(cache)).splitlines(),'q8')) == 3
assert len(m.cache_records([f'FDEC305 cache role={i} flags=28 ubatch=512' for i in range(3)],'baseline')) == 3
for broken in (cache[:-1], cache+[cache[0]], [line.replace('flags=7','flags=-1') for line in cache],
               [line.replace('ubatch=512','ubatch=2048') for line in cache],
               [line.replace('flags=7','flags=3') for line in cache]):
    try:
        m.cache_records(broken,'q8')
    except (ValueError,RuntimeError):
        pass
    else:
        raise AssertionError('invalid cache telemetry accepted')
print('PASS: phase-aware recount, guard and resource-owner checks')
