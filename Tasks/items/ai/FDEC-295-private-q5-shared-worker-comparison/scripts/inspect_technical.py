#!/usr/bin/env python3
"""Inspect the random Q5 fixture with the pinned GGUF reader."""
import hashlib
import json
import os
import resource
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path('/root/fdec295-q5-worker-20261206')
CONVERTER_SHA = '3ac2930f6832f552670d500c0f9771ce73dbea06bb30099caffbeb4c7b657fdf'
INSPECTOR_SHA = '7d59d0bb0a507efd8a01d043f3bb7217ed79e4e449d85828c802487eb496c288'
CLEANER_SHA = '62486e74e3ab53a5b16178b00fd496603d50d88ee4941050be8e464cdcf8f317'
CONTROLLER_SHA = 'd3ed7b91f68fe98b26551f6a73558f153ba7849c956ac2aafda90adc3db38026'
QUANT_HELPER_SHA = 'c0ea2b1255fe98cd2e7c068cda7f09ad20fd960bca2085fc8757a565bf562de1'
TECH_SHA = '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'
TOOL_ROOT = Path('/root/fdec267-quantization-20261205')

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0)); sys.dont_write_bytecode = True
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or sys.argv[1:]: raise RuntimeError('invalid inspection')
    # This file is transferred with a matching hash and executed only in an
    # isolated unit; the prior helper validates every original input.
    info = ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or ROOT.resolve(strict=True) != ROOT:
        raise RuntimeError('invalid private root')
    converter_path = ROOT/'convert_v2.py'
    fd = os.open(converter_path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info = os.fstat(file.fileno()); data = file.read(65537)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o077 or len(data) > 65536
            or hashlib.sha256(data).hexdigest() != CONVERTER_SHA):
        raise RuntimeError('converter changed')
    import types
    converter = types.ModuleType('fdec295_converter'); converter.__file__ = str(converter_path)
    exec(compile(data,str(converter_path),'exec'),converter.__dict__)
    prior = converter.load_previous(); prior.private(ROOT,True)
    common = prior.load_old().load_common(); group = common.isolation('fdec295-inspect-technical-v2')
    before = prior.verify(); converter.verify_inputs(
        common.module('fdec295_quantizer',TOOL_ROOT/'quantize_candidates_v2.py',QUANT_HELPER_SHA), common)
    report_path = ROOT/'technical-v2-conversion.json'; terminal_path = ROOT/'technical-v2-conversion-terminal.json'
    candidate = ROOT/'technical-v2-q5.gguf'; log = ROOT/'technical-v2-quantizer.log'
    for path in (report_path,terminal_path,candidate,log): prior.private(path)
    report_bytes = report_path.read_bytes(); terminal_bytes = terminal_path.read_bytes()
    report_sha = hashlib.sha256(report_bytes).hexdigest(); terminal_sha = hashlib.sha256(terminal_bytes).hexdigest()
    report = json.loads(report_bytes); terminal = json.loads(terminal_bytes)
    state = terminal.get('state',{})
    if (terminal.get('schema') != 'fdec295-conversion-terminal/v1' or terminal.get('phase') != 'complete'
            or terminal.get('unit') != 'fdec295-convert-technical-v2'
            or tuple(state.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                != ('loaded','active','exited','success','1','0')
            or state.get('ControlGroup') not in ('','/system.slice/fdec295-convert-technical-v2.service')
            or terminal.get('converter_sha256') != CONVERTER_SHA or terminal.get('controller_sha256') != CONTROLLER_SHA
            or terminal.get('report_sha256') != report_sha
            or terminal.get('candidate_sha256') != sha(candidate) or report.get('candidate_sha256') != sha(candidate)
            or report.get('schema') != 'fdec295-conversion/v1' or report.get('phase') != 'complete'
            or report.get('mode') != 'technical-v2' or report.get('source_sha256') != TECH_SHA
            or report.get('source_bytes') != 15676512 or report.get('candidate_bytes') != candidate.stat().st_size
            or report.get('log_sha256') != sha(log) or report.get('real_mail') is not False
            or report.get('pruning') is not False or report.get('importance_matrix') is not False
            or report.get('input_binding') != before or report.get('format') != 'Q5_K_M'):
        raise RuntimeError('technical conversion proof mismatch')
    unit_group = Path('/sys/fs/cgroup/system.slice/fdec295-convert-technical-v2.service')
    if unit_group.exists() and dict(line.split() for line in (unit_group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('conversion still running')
    if os.path.lexists(ROOT/'technical-v2-conversion-uncertain.json'):
        raise RuntimeError('conversion requires reconciliation')
    cleaner = common.LEGACY/'clean_gguf.py'
    inspector_path = common.ROOT/'inspect_technical.py'
    if sha(cleaner) != CLEANER_SHA or sha(inspector_path) != INSPECTOR_SHA:
        raise RuntimeError('GGUF verification tool changed')
    def verify_clean():
        subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',
                        '/usr/bin/python3','-I','-B',str(cleaner),'verify'],stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300,check=True)
    verify_clean()
    clean = common.LEGACY/'gguf-py-clean-v1'; common.private(clean,True)
    if any(n == 'gguf' or n.startswith('gguf.') for n in sys.modules):
        raise RuntimeError('GGUF namespace already loaded')
    sys.path.insert(0,str(clean)); import gguf
    def verify_modules():
        modules = [m for name,m in sys.modules.items() if name == 'gguf' or name.startswith('gguf.')]
        if not modules or any(not getattr(m,'__file__',None) or not Path(m.__file__).resolve().is_relative_to(clean) for m in modules):
            raise RuntimeError('unexpected GGUF package')
    verify_modules()
    inspector = common.module('fdec295_inspector',inspector_path,INSPECTOR_SHA)
    source = converter.TECH
    if sha(source) != TECH_SHA: raise RuntimeError('technical source changed')
    baseline = inspector.inspect(gguf,source)
    observed = inspector.inspect(gguf,candidate)
    keys = ('tokenizer','config','tensors')
    if (any(baseline[k] != observed[k] for k in keys) or observed['file_type'] != 17
            or not any(name.startswith('Q') and count > 0 for name,count in observed['types'].items())):
        raise RuntimeError('Q5 GGUF structure mismatch')
    if (prior.verify() != before or sha(source) != TECH_SHA or sha(candidate) != report['candidate_sha256']
            or sha(report_path) != report_sha or sha(terminal_path) != terminal_sha
            or sha(log) != report['log_sha256'] or sha(inspector_path) != INSPECTOR_SHA or sha(cleaner) != CLEANER_SHA):
        raise RuntimeError('inspection inputs changed')
    verify_modules(); verify_clean()
    if unit_group.exists() and dict(line.split() for line in (unit_group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('conversion still running')
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')): raise RuntimeError('resource limit event')
    result = {'schema':'fdec295-technical-inspection/v1','phase':'complete','real_mail':False,
              'file_type':observed['file_type'],'tensor_types':observed['types'],
              'q5_k_present':observed['types'].get('Q5_K',0) > 0,
              'structure_matches':True,'candidate_sha256':report['candidate_sha256'],
              'conversion_terminal_sha256':terminal_sha,'memory_events':events}
    converter.save(ROOT/'technical-v2-inspection.json',result)
    print('Technical Q5 GGUF inspection complete.')

if __name__ == '__main__': main()
