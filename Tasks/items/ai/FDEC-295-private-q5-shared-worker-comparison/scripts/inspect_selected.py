#!/usr/bin/env python3
"""Inspect the selected Q5 GGUF using the checked source-only reader."""
import hashlib
import json
import os
import resource
import stat
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec295-q5-worker-20261206')
CONVERTER_SHA = 'd086aa46e77797e29d77478fde21fa6a5781d72647712a914cf4696f91cf6f6f'
CONTROLLER_SHA = 'a56dac0230079069ace3130a6c92f9b099a7a624de0338a568752433c9d4d9e1'
GATE_SHA = 'c1a83bdf01ac9758f24b2fa5767d08195cce80bcaff7997620d1added2c91cb7'
INSPECTOR_SHA = '7d59d0bb0a507efd8a01d043f3bb7217ed79e4e449d85828c802487eb496c288'
CLEANER_SHA = '62486e74e3ab53a5b16178b00fd496603d50d88ee4941050be8e464cdcf8f317'
OLD_RUNNER_SHA = '79713841af5872ac4d87ed2ede2a1229e1811a08efb09ff1cdfe8a906c257040'

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def load_selected_converter():
    info=ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077 or ROOT.resolve(strict=True)!=ROOT:
        raise RuntimeError('invalid private root')
    path=ROOT/'convert_selected.py'; fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info=os.fstat(file.fileno()); data=file.read(65537)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)&0o077
            or len(data)>65536 or hashlib.sha256(data).hexdigest()!=CONVERTER_SHA):
        raise RuntimeError('selected converter changed')
    module=types.ModuleType('fdec295_selected_converter'); module.__file__=str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def empty_conversion():
    unit='fdec295-convert-selected-v1'; group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0':
        raise RuntimeError('selected conversion still running')
    if os.path.lexists(ROOT/'selected-v1-conversion-uncertain.json'):
        raise RuntimeError('selected conversion requires reconciliation')

def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0)); sys.dont_write_bytecode=True
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or sys.argv[1:]: raise RuntimeError('invalid selected inspection')
    selected_converter=load_selected_converter(); gate=selected_converter.load_gate()
    converter=gate.converter_module(); prior=converter.load_previous(); common=prior.load_old().load_common()
    group=common.isolation('fdec295-inspect-selected-v1'); before=gate.verify()
    old=common.module('fdec295_inspect_old',common.ROOT/'run_case.py',OLD_RUNNER_SHA)
    legacy=common.module('fdec295_inspect_legacy',common.LEGACY/'run_case.py',old.LEGACY_SHA)
    selected,_,_,_=legacy.inputs(); source,source_sha,source_size=selected['base']
    report_path=ROOT/'selected-v1-conversion.json'; terminal_path=ROOT/'selected-v1-conversion-terminal.json'
    candidate=ROOT/'selected-v1-q5.gguf'; log=ROOT/'selected-v1-quantizer.log'
    for path in (report_path,terminal_path,candidate,log): prior.private(path)
    report_bytes=report_path.read_bytes(); terminal_bytes=terminal_path.read_bytes()
    report_sha=hashlib.sha256(report_bytes).hexdigest(); terminal_sha=hashlib.sha256(terminal_bytes).hexdigest()
    report=json.loads(report_bytes); terminal=json.loads(terminal_bytes); state=terminal.get('state',{})
    candidate_sha=common.sha(candidate)
    if (terminal.get('schema')!='fdec295-selected-conversion-terminal/v1' or terminal.get('phase')!='complete'
            or terminal.get('unit')!='fdec295-convert-selected-v1'
            or tuple(state.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                !=('loaded','active','exited','success','1','0')
            or state.get('ControlGroup') not in ('','/system.slice/fdec295-convert-selected-v1.service')
            or terminal.get('converter_sha256')!=CONVERTER_SHA or terminal.get('controller_sha256')!=CONTROLLER_SHA
            or terminal.get('technical_gate_sha256')!=GATE_SHA or terminal.get('report_sha256')!=report_sha
            or terminal.get('candidate_sha256')!=candidate_sha
            or report.get('schema')!='fdec295-selected-conversion/v1' or report.get('phase')!='complete'
            or report.get('mode')!='selected-v1' or report.get('format')!='Q5_K_M' or report.get('threads')!=2
            or report.get('real_mail') is not False or report.get('pruning') is not False or report.get('importance_matrix') is not False
            or report.get('technical_gate')!=before or report.get('source_sha256')!=source_sha or report.get('source_bytes')!=source_size
            or report.get('candidate_sha256')!=candidate_sha or report.get('candidate_bytes')!=candidate.stat().st_size
            or report.get('log_sha256')!=sha(log)):
        raise RuntimeError('selected conversion proof mismatch')
    empty_conversion()
    cleaner=common.LEGACY/'clean_gguf.py'; inspector_path=common.ROOT/'inspect_technical.py'
    if sha(cleaner)!=CLEANER_SHA or sha(inspector_path)!=INSPECTOR_SHA: raise RuntimeError('GGUF verification tool changed')
    def verify_clean():
        subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',
                        '/usr/bin/python3','-I','-B',str(cleaner),'verify'],stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300,check=True)
    verify_clean(); clean=common.LEGACY/'gguf-py-clean-v1'; common.private(clean,True)
    if any(n=='gguf' or n.startswith('gguf.') for n in sys.modules): raise RuntimeError('GGUF namespace already loaded')
    sys.path.insert(0,str(clean)); import gguf
    def verify_modules():
        modules=[m for name,m in sys.modules.items() if name=='gguf' or name.startswith('gguf.')]
        if not modules or any(not getattr(m,'__file__',None) or not Path(m.__file__).resolve().is_relative_to(clean) for m in modules):
            raise RuntimeError('unexpected GGUF package')
    verify_modules(); inspector=common.module('fdec295_selected_inspector',inspector_path,INSPECTOR_SHA)
    baseline=inspector.inspect(gguf,source); observed=inspector.inspect(gguf,candidate)
    if (any(baseline[k]!=observed[k] for k in ('tokenizer','config','tensors')) or observed['file_type']!=17
            or observed['types'].get('Q5_K',0)<=0):
        raise RuntimeError('selected Q5 GGUF structure mismatch')
    if (gate.verify()!=before or common.sha(source)!=source_sha or common.sha(candidate)!=candidate_sha
            or sha(report_path)!=report_sha or sha(terminal_path)!=terminal_sha or sha(log)!=report['log_sha256']
            or sha(cleaner)!=CLEANER_SHA or sha(inspector_path)!=INSPECTOR_SHA):
        raise RuntimeError('selected inspection inputs changed')
    verify_modules(); verify_clean(); empty_conversion()
    events={k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1)!=0 for k in ('oom','oom_kill','max')): raise RuntimeError('resource limit event')
    converter.save(ROOT/'selected-v1-inspection.json',{'schema':'fdec295-selected-inspection/v1','phase':'complete',
        'real_mail':False,'file_type':observed['file_type'],'tensor_types':observed['types'],'q5_k_present':True,
        'structure_matches':True,'candidate_sha256':candidate_sha,'conversion_terminal_sha256':terminal_sha,'memory_events':events})
    print('Selected Q5 GGUF inspection complete.')

if __name__=='__main__': main()
