#!/usr/bin/env python3
"""Exercise fail-closed transient-unit reconciliation with synthetic states."""
import os
import stat
import sys
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
for path in (Path('/root'),BASE):
    m=path.lstat()
    if not stat.S_ISDIR(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('invalid private directory')
if os.path.lexists(BASE/'__pycache__'): raise RuntimeError('unexpected bytecode cache')
sys.path.insert(0,str(BASE)); import unit_state

class Response:
    returncode=0
    def __init__(self,state,sub,group='',load='loaded'):
        self.stdout=f'LoadState={load}\nActiveState={state}\nSubState={sub}\nControlGroup={group}\n'
class FakePath:
    exists_value=False
    events='populated 0\n'
    def __init__(self,*args): pass
    def __truediv__(self,other): return self
    def exists(self): return self.exists_value
    def read_text(self,**kwargs): return self.events

unit_state.Path=FakePath
name='fdec282-case-example'
def simulate(state,sub,group='',exists=False,events='populated 0\n',load='loaded'):
    FakePath.exists_value=exists; FakePath.events=events
    unit_state.subprocess.run=lambda *args,**kwargs:Response(state,sub,group,load)
    return unit_state.terminal(name)
assert simulate('inactive','dead',load='not-found')
assert simulate('failed','failed','/system.slice/'+name+'.service',True)
assert not simulate('activating','start')
assert not simulate('deactivating','stop-sigterm')
assert not simulate('inactive','dead','/system.slice/'+name+'.service',True,'populated 1\n')
assert not simulate('inactive','dead','/system.slice/other.service',True)
assert not simulate('inactive','dead','/system.slice/'+name+'.service',False)
assert not unit_state.terminal('../invalid')
print('PASS: terminal states require an empty or absent expected cgroup.')
