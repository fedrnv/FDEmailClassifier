#!/usr/bin/env python3
"""Revalidate the selected Q5 conversion and inspection before worker tests."""
import hashlib
import json
import os
import stat
import sys
import types
from pathlib import Path

ROOT=Path('/root/fdec295-q5-worker-20261206')
GATE_SHA='c1a83bdf01ac9758f24b2fa5767d08195cce80bcaff7997620d1added2c91cb7'
SCRIPTS={
    'convert_selected.py':'d086aa46e77797e29d77478fde21fa6a5781d72647712a914cf4696f91cf6f6f',
    'launch_selected_conversion.py':'a56dac0230079069ace3130a6c92f9b099a7a624de0338a568752433c9d4d9e1',
    'inspect_selected.py':'b03db0d0ff0266907aaad6da3b80c601962ef79f41e72d5f9a4684660d8d9649',
    'launch_selected_inspection.py':'ef19ec7514b17d8203b4632fbee4a5b278bee936f3802d82bd39a292e4e17ffe',
}
QUANT_HELPER_SHA='c0ea2b1255fe98cd2e7c068cda7f09ad20fd960bca2085fc8757a565bf562de1'
OLD_RUNNER_SHA='79713841af5872ac4d87ed2ede2a1229e1811a08efb09ff1cdfe8a906c257040'

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def load_gate():
    info=ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077 or ROOT.resolve(strict=True)!=ROOT:
        raise RuntimeError('invalid private root')
    path=ROOT/'technical_gate.py'; fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info=os.fstat(file.fileno()); data=file.read(65537)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)&0o077
            or len(data)>65536 or hashlib.sha256(data).hexdigest()!=GATE_SHA):
        raise RuntimeError('technical gate changed')
    module=types.ModuleType('fdec295_technical_gate'); module.__file__=str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def verify():
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13): raise RuntimeError('invalid selected gate')
    gate=load_gate(); technical=gate.verify(); converter=gate.converter_module(); prior=converter.load_previous()
    common=prior.load_old().load_common()
    for name,digest in SCRIPTS.items():
        path=ROOT/name; prior.private(path)
        if sha(path)!=digest: raise RuntimeError('selected script changed')
    old=common.module('fdec295_selected_gate_old',common.ROOT/'run_case.py',OLD_RUNNER_SHA)
    legacy=common.module('fdec295_selected_gate_legacy',common.LEGACY/'run_case.py',old.LEGACY_SHA)
    selected,_,_,corpus_sha=legacy.inputs(); source,source_sha,source_size=selected['base']
    if corpus_sha!=technical.get('corpus_sha256'): raise RuntimeError('invented corpus mismatch')
    helper=common.module('fdec295_selected_gate_quantizer',Path('/root/fdec267-quantization-20261205/quantize_candidates_v2.py'),QUANT_HELPER_SHA)
    converter.verify_inputs(helper,common)
    if (source_sha,source_size)!=helper.EXPECTED['base_encoder'] or common.sha(source)!=source_sha:
        raise RuntimeError('selected original mismatch')
    names=('selected-v1-conversion.json','selected-v1-conversion-terminal.json',
           'selected-v1-inspection.json','selected-v1-inspection-terminal.json')
    records={name:gate.load(ROOT/name) for name in names}
    conversion,conversion_sha=records[names[0]]; conversion_terminal,conversion_terminal_sha=records[names[1]]
    inspection,inspection_sha=records[names[2]]; inspection_terminal,inspection_terminal_sha=records[names[3]]
    model=ROOT/'selected-v1-q5.gguf'; log=ROOT/'selected-v1-quantizer.log'
    for path in (model,log): prior.private(path)
    model_sha=sha(model); tensor_types=inspection.get('tensor_types')
    if (conversion_terminal.get('schema')!='fdec295-selected-conversion-terminal/v1'
            or conversion_terminal.get('converter_sha256')!=SCRIPTS['convert_selected.py']
            or conversion_terminal.get('controller_sha256')!=SCRIPTS['launch_selected_conversion.py']
            or conversion_terminal.get('technical_gate_sha256')!=GATE_SHA
            or conversion_terminal.get('report_sha256')!=conversion_sha or conversion_terminal.get('candidate_sha256')!=model_sha
            or conversion.get('schema')!='fdec295-selected-conversion/v1' or conversion.get('phase')!='complete'
            or conversion.get('mode')!='selected-v1' or conversion.get('format')!='Q5_K_M' or conversion.get('threads')!=2
            or conversion.get('real_mail') is not False or conversion.get('pruning') is not False
            or conversion.get('importance_matrix') is not False or conversion.get('technical_gate')!=technical
            or conversion.get('source_sha256')!=source_sha or conversion.get('source_bytes')!=source_size
            or conversion.get('candidate_sha256')!=model_sha or conversion.get('candidate_bytes')!=model.stat().st_size
            or conversion.get('log_sha256')!=sha(log)):
        raise RuntimeError('selected conversion mismatch')
    if (inspection_terminal.get('schema')!='fdec295-selected-inspection-terminal/v1'
            or inspection_terminal.get('inspector_sha256')!=SCRIPTS['inspect_selected.py']
            or inspection_terminal.get('controller_sha256')!=SCRIPTS['launch_selected_inspection.py']
            or inspection_terminal.get('report_sha256')!=inspection_sha or inspection_terminal.get('candidate_sha256')!=model_sha
            or inspection.get('schema')!='fdec295-selected-inspection/v1' or inspection.get('phase')!='complete'
            or inspection.get('real_mail') is not False or inspection.get('structure_matches') is not True
            or inspection.get('file_type')!=17 or inspection.get('q5_k_present') is not True
            or not isinstance(tensor_types,dict) or not set(tensor_types).issubset({'F32','Q5_K','Q6_K'})
            or any(type(value) is not int or value<=0 for value in tensor_types.values()) or tensor_types.get('Q5_K',0)<=0
            or inspection.get('candidate_sha256')!=model_sha or inspection.get('conversion_terminal_sha256')!=conversion_terminal_sha):
        raise RuntimeError('selected inspection mismatch')
    gate.state(conversion_terminal,'fdec295-convert-selected-v1')
    gate.state(inspection_terminal,'fdec295-inspect-selected-v1')
    for phase in ('conversion','inspection'):
        if os.path.lexists(ROOT/('selected-v1-'+phase+'-uncertain.json')): raise RuntimeError('selected unit needs reconciliation')
    if gate.verify()!=technical or common.sha(source)!=source_sha or sha(model)!=model_sha or sha(log)!=conversion['log_sha256']:
        raise RuntimeError('selected inputs changed')
    for name,(_,digest) in records.items():
        if sha(ROOT/name)!=digest: raise RuntimeError('selected proof changed')
    for name,digest in SCRIPTS.items():
        if sha(ROOT/name)!=digest: raise RuntimeError('selected script changed')
    gate.state(conversion_terminal,'fdec295-convert-selected-v1'); gate.state(inspection_terminal,'fdec295-inspect-selected-v1')
    return {'technical':technical,'corpus_sha256':corpus_sha,'candidate_sha256':model_sha,
            'candidate_bytes':model.stat().st_size,'conversion_terminal_sha256':conversion_terminal_sha,
            'inspection_terminal_sha256':inspection_terminal_sha}

if __name__=='__main__':
    verify()
    print('Private selected Q5 chain verified.')
