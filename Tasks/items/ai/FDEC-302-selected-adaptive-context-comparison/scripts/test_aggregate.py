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
        lines += [f'FDEC302 guard role={role} general=1 tokens=70 capacity={context}',
                  f'FDEC302 guard role={role} general=1 tokens=50 capacity={context}',
                  f'FDEC302 generation role={role} tokens=70 context={context} reserve=512',
                  f'FDEC302 decode role={role} kind=general status=0',
                  f'FDEC302 role={role} kind=general outcome=UncalibratedModel status=Classified attempts=1']
    lines += [f'FDEC302 guard role=2 general=0 tokens=30 capacity={context}',
              f'FDEC302 decode role=2 kind=security status=0 tokens=30 context={context}',
              'FDEC302 role=2 kind=security outcome=ok']
    return '\n'.join(lines)+'\n'

fixed = 'FDEC302 request index=0\nFDEC302 phase=first_begin context=2048\n'+successful(2048)+'FDEC302 phase=first_end context=2048 context_error=false\n'
trace = m.records(fixed,[0])[0]
assert m.check_result_trace('large',{'outcome':'schema_valid','native_decode_calls':2},trace) == ['first_begin','first_end']
adaptive = ('FDEC302 request index=24\nFDEC302 phase=first_begin context=1280\n'
            'FDEC302 guard role=0 general=1 tokens=-1300 capacity=1280\n'
            'FDEC302 role=0 kind=general outcome=error status=context attempts=0\n'
            'FDEC302 phase=first_end context=1280 context_error=true\n'
            'FDEC302 phase=large_open_begin owners=0\nFDEC302 phase=large_open_done owners=1 millis=3\n'
            'FDEC302 phase=retry_begin context=2048\n'+successful(2048)+
            'FDEC302 phase=retry_end context_error=false\nFDEC302 phase=restore_begin owners=0\n'
            'FDEC302 phase=restore_done owners=1 context=1280 millis=4\n')
trace = m.records(adaptive,[24])[24]
assert len(m.check_result_trace('adaptive',{'outcome':'schema_valid','native_decode_calls':2},trace)) == 8
for broken in (adaptive.replace('restore_done owners=1','restore_done owners=2'),
               adaptive.replace('FDEC302 decode role=2 kind=security status=0 tokens=30 context=2048\n',''),
               adaptive.replace('FDEC302 phase=first_end context=1280 context_error=true\n','')):
    try:
        parsed=m.records(broken,[24])[24]
        m.check_result_trace('adaptive',{'outcome':'schema_valid','native_decode_calls':2},parsed)
    except (ValueError,RuntimeError,KeyError):
        pass
    else:
        raise AssertionError('malformed telemetry accepted')
print('PASS: phase-aware recount, guard and resource-owner checks')
