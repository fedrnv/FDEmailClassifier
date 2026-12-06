#!/usr/bin/env python3
"""Revalidate the complete protected random-Q5 technical chain."""
import hashlib
import json
import os
import stat
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec295-q5-worker-20261206')
CONVERTER_SHA = '3ac2930f6832f552670d500c0f9771ce73dbea06bb30099caffbeb4c7b657fdf'
SCRIPTS = {
    'convert_v2.py': CONVERTER_SHA,
    'launch_technical_v2_conversion.py': 'd3ed7b91f68fe98b26551f6a73558f153ba7849c956ac2aafda90adc3db38026',
    'inspect_technical.py': 'd5bedbd5ec46f33e434c3660a7ff7661bf484be3fbb0abdfeb116e87e84c7eb3',
    'launch_technical_inspection.py': '3de3bcbe6f68855cc973537f07f6155f17828fb828043249bff0c7b0ba824d4b',
    'technical_probe.py': 'b398353932ceffd22ac412b3d7e4d66733d62d87f94d4848afccd33327ec8b05',
    'launch_technical_probe.py': '04d4cbdd2cf551264e429dd80bf4f92bbcd918058918712585a696af52f93c5d',
}
OLD_RUNNER_SHA = '79713841af5872ac4d87ed2ede2a1229e1811a08efb09ff1cdfe8a906c257040'

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def private(path,directory=False):
    info = path.lstat(); kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
            or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
        raise RuntimeError('invalid private object')

def load(path):
    private(path)
    fd = os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info = os.fstat(file.fileno()); data = file.read(4*1024*1024+1)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or len(data)>4*1024*1024:
        raise RuntimeError('invalid proof')
    return json.loads(data),hashlib.sha256(data).hexdigest()

def state(proof,unit):
    item = proof.get('state',{})
    if (proof.get('phase') != 'complete' or proof.get('unit') != unit
            or tuple(item.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                != ('loaded','active','exited','success','1','0')
            or item.get('ControlGroup') not in ('','/system.slice/'+unit+'.service')):
        raise RuntimeError('technical terminal mismatch')
    group = Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('technical unit still running')

def converter_module():
    path = ROOT/'convert_v2.py'; private(path)
    fd = os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info = os.fstat(file.fileno()); data = file.read(65537)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or len(data)>65536 or hashlib.sha256(data).hexdigest()!=CONVERTER_SHA:
        raise RuntimeError('technical converter changed')
    module = types.ModuleType('fdec295_gate_converter'); module.__file__ = str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def verify():
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13): raise RuntimeError('invalid private gate')
    private(ROOT,True)
    for name,digest in SCRIPTS.items():
        path=ROOT/name; private(path)
        if sha(path)!=digest: raise RuntimeError('technical script changed')
    converter = converter_module(); prior = converter.load_previous()
    before = prior.verify(); common = prior.load_old().load_common()
    old = common.module('fdec295_gate_old_runner',common.ROOT/'run_case.py',OLD_RUNNER_SHA)
    legacy = common.module('fdec295_gate_legacy',common.LEGACY/'run_case.py',old.LEGACY_SHA)
    original,adapter_a,adapter_b = old.technical_inputs('tech-f16')
    _,_,corpus_sha = old.technical_corpus(legacy)
    names = ('technical-v2-conversion.json','technical-v2-conversion-terminal.json',
             'technical-v2-inspection.json','technical-v2-inspection-terminal.json',
             'technical-v2-probe.json','technical-v2-probe-terminal.json')
    records = {name:load(ROOT/name) for name in names}
    conversion,conversion_sha = records[names[0]]; conversion_terminal,conversion_terminal_sha = records[names[1]]
    inspection,inspection_sha = records[names[2]]; inspection_terminal,inspection_terminal_sha = records[names[3]]
    probe,probe_sha = records[names[4]]; probe_terminal,probe_terminal_sha = records[names[5]]
    model = ROOT/'technical-v2-q5.gguf'; qlog = ROOT/'technical-v2-quantizer.log'
    output = ROOT/'technical-v2-probe.bin'; plog = ROOT/'technical-v2-probe.stderr'
    for path in (model,qlog,output,plog): private(path)
    model_sha = sha(model); output_sha = sha(output)
    if (conversion_terminal.get('schema') != 'fdec295-conversion-terminal/v1'
            or conversion_terminal.get('converter_sha256') != CONVERTER_SHA
            or conversion_terminal.get('controller_sha256') != SCRIPTS['launch_technical_v2_conversion.py']
            or conversion_terminal.get('report_sha256') != conversion_sha or conversion_terminal.get('candidate_sha256') != model_sha
            or conversion.get('schema') != 'fdec295-conversion/v1' or conversion.get('phase') != 'complete'
            or conversion.get('mode') != 'technical-v2' or conversion.get('format') != 'Q5_K_M'
            or conversion.get('real_mail') is not False or conversion.get('pruning') is not False
            or conversion.get('importance_matrix') is not False or conversion.get('input_binding') != before
            or conversion.get('source_sha256') != original[1] or conversion.get('source_bytes') != original[2]
            or conversion.get('candidate_sha256') != model_sha or conversion.get('candidate_bytes') != model.stat().st_size
            or conversion.get('log_sha256') != sha(qlog)):
        raise RuntimeError('technical conversion mismatch')
    if (inspection_terminal.get('schema') != 'fdec295-inspection-terminal/v1'
            or inspection_terminal.get('inspector_sha256') != SCRIPTS['inspect_technical.py']
            or inspection_terminal.get('controller_sha256') != SCRIPTS['launch_technical_inspection.py']
            or inspection_terminal.get('report_sha256') != inspection_sha or inspection_terminal.get('candidate_sha256') != model_sha
            or inspection.get('schema') != 'fdec295-technical-inspection/v1' or inspection.get('phase') != 'complete'
            or inspection.get('real_mail') is not False or inspection.get('structure_matches') is not True
            or inspection.get('file_type') != 17 or type(inspection.get('q5_k_present')) is not bool
            or not isinstance(inspection.get('tensor_types'),dict)
            or inspection['q5_k_present'] != (inspection['tensor_types'].get('Q5_K',0)>0)
            or not any(name.startswith('Q') and type(count) is int and count>0 for name,count in inspection['tensor_types'].items())
            or inspection.get('candidate_sha256') != model_sha
            or inspection.get('conversion_terminal_sha256') != conversion_terminal_sha):
        raise RuntimeError('technical inspection mismatch')
    binary = common.LEGACY/'shared-base-probe-v3'; build = common.LEGACY/'probe-build-v3.json'
    for path in (binary,build): private(path)
    if (sha(binary) != old.PROBE_BINARY_SHA or sha(build) != old.PROBE_PROOF_SHA
            or probe_terminal.get('schema') != 'fdec295-probe-terminal/v1'
            or probe_terminal.get('probe_sha256') != SCRIPTS['technical_probe.py']
            or probe_terminal.get('controller_sha256') != SCRIPTS['launch_technical_probe.py']
            or probe_terminal.get('report_sha256') != probe_sha or probe_terminal.get('candidate_sha256') != model_sha
            or probe_terminal.get('output_sha256') != output_sha or probe_terminal.get('inspection_terminal_sha256') != inspection_terminal_sha
            or probe.get('schema') != 'fdec295-technical-probe/v1' or probe.get('phase') != 'complete'
            or probe.get('real_mail') is not False or probe.get('production_guard_executed') is not False
            or probe.get('adapter_effect_checked') is not True or probe.get('native_probe_sha256') != old.PROBE_BINARY_SHA
            or probe.get('candidate_sha256') != model_sha or probe.get('inspection_terminal_sha256') != inspection_terminal_sha
            or probe.get('output_sha256') != output_sha or probe.get('log_sha256') != sha(plog)
            or probe.get('corpus_sha256') != corpus_sha or probe.get('fixture_tensor_types') != inspection['tensor_types']
            or probe.get('fixture_q5_k_present') != inspection['q5_k_present']
            or type(probe.get('completed_records')) is not int or type(probe.get('unfinished_records')) is not int
            or probe['completed_records']+probe['unfinished_records'] != 52
            or probe.get('inputs') != [{'sha256':item[1],'size':item[2]} for item in [(model,model_sha,model.stat().st_size),adapter_a,adapter_b]]):
        raise RuntimeError('technical probe mismatch')
    for proof,unit in ((conversion_terminal,'fdec295-convert-technical-v2'),
                       (inspection_terminal,'fdec295-inspect-technical-v2'),
                       (probe_terminal,'fdec295-probe-technical-v2')):
        state(proof,unit)
    for phase in ('conversion','inspection','probe'):
        if os.path.lexists(ROOT/('technical-v2-'+phase+'-uncertain.json')):
            raise RuntimeError('technical unit needs reconciliation')
    if prior.verify() != before: raise RuntimeError('technical inputs changed')
    for name,(_,digest) in records.items():
        if sha(ROOT/name) != digest: raise RuntimeError('technical proof changed')
    for name,digest in SCRIPTS.items():
        if sha(ROOT/name) != digest: raise RuntimeError('technical script changed')
    if (sha(model) != model_sha or sha(output) != output_sha or sha(qlog) != conversion['log_sha256']
            or sha(plog) != probe['log_sha256'] or sha(binary) != old.PROBE_BINARY_SHA or sha(build) != old.PROBE_PROOF_SHA):
        raise RuntimeError('technical artifact changed')
    return {'input_binding':before,'corpus_sha256':corpus_sha,'technical_candidate_sha256':model_sha,
            'conversion_terminal_sha256':conversion_terminal_sha,'inspection_terminal_sha256':inspection_terminal_sha,
            'probe_terminal_sha256':probe_terminal_sha,'probe_output_sha256':output_sha,
            'fixture_q5_k_present':inspection['q5_k_present']}

if __name__ == '__main__':
    verify()
    print('Private technical chain verified.')
