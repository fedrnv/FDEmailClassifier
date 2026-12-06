#!/usr/bin/env python3
"""Convert the selected F16 base only after the protected technical gate."""
import hashlib
import os
import resource
import shutil
import signal
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path('/root/fdec295-q5-worker-20261206')
GATE_SHA = 'c1a83bdf01ac9758f24b2fa5767d08195cce80bcaff7997620d1added2c91cb7'
QUANT_HELPER_SHA = 'c0ea2b1255fe98cd2e7c068cda7f09ad20fd960bca2085fc8757a565bf562de1'
OLD_RUNNER_SHA = '79713841af5872ac4d87ed2ede2a1229e1811a08efb09ff1cdfe8a906c257040'

def load_gate():
    info = ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode)&0o077 or ROOT.resolve(strict=True)!=ROOT:
        raise RuntimeError('invalid private root')
    path = ROOT/'technical_gate.py'; fd = os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info = os.fstat(file.fileno()); data = file.read(65537)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode)&0o077
            or len(data)>65536 or hashlib.sha256(data).hexdigest()!=GATE_SHA):
        raise RuntimeError('technical gate changed')
    module = types.ModuleType('fdec295_gate'); module.__file__ = str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(2*1024**3,2*1024**3))
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or sys.argv[1:]: raise RuntimeError('invalid selected conversion')
    gate = load_gate(); converter = gate.converter_module(); prior = converter.load_previous()
    common = prior.load_old().load_common(); group = common.isolation('fdec295-convert-selected-v1')
    if shutil.disk_usage(ROOT).free < 4*1024**3: raise RuntimeError('insufficient disk headroom')
    before = gate.verify()
    helper = common.module('fdec295_quantizer',Path('/root/fdec267-quantization-20261205/quantize_candidates_v2.py'),QUANT_HELPER_SHA)
    converter.verify_inputs(helper,common)
    old = common.module('fdec295_selected_old',common.ROOT/'run_case.py',OLD_RUNNER_SHA)
    legacy = common.module('fdec295_selected_legacy',common.LEGACY/'run_case.py',old.LEGACY_SHA)
    selected,_,_,_ = legacy.inputs(); source,source_sha,size = selected['base']
    if (source_sha,size) != helper.EXPECTED['base_encoder'] or common.sha(source)!=source_sha:
        raise RuntimeError('selected source mismatch')
    output = ROOT/'selected-v1-q5.gguf'; log = ROOT/'selected-v1-quantizer.log'; report = ROOT/'selected-v1-conversion.json'
    if any(os.path.lexists(p) for p in (output,log,report)): raise RuntimeError('conversion already attempted; reconcile')
    binary = helper.BIN/'llama-quantize'
    help_result = subprocess.run([str(binary),'--help'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,cwd=helper.BIN,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'},timeout=30)
    if help_result.returncode not in (0,1) or len(help_result.stdout)>65536 or b'Q5_K_M' not in help_result.stdout:
        raise RuntimeError('quantizer format unavailable')
    fd = os.open(log,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600); started = time.monotonic()
    with os.fdopen(fd,'wb') as stream:
        child = subprocess.Popen([str(binary),str(source),str(output),'Q5_K_M','2'],stdin=subprocess.DEVNULL,
            stdout=stream,stderr=subprocess.STDOUT,cwd=helper.BIN,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'},start_new_session=True)
        try: code = child.wait(timeout=600)
        except BaseException:
            if child.poll() is None: os.killpg(child.pid,signal.SIGKILL); child.wait()
            raise
        stream.flush(); os.fsync(stream.fileno())
    elapsed = time.monotonic()-started
    if code!=0: raise RuntimeError('conversion failed; inspect protected log')
    info = prior.private(output)
    if not 0<info.st_size<size: raise RuntimeError('candidate size invalid')
    if common.sha(source)!=source_sha or gate.verify()!=before: raise RuntimeError('conversion inputs changed')
    converter.verify_inputs(helper,common)
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1)!=0 for k in ('oom','oom_kill','max')): raise RuntimeError('resource limit event')
    converter.save(report,{'schema':'fdec295-selected-conversion/v1','phase':'complete','mode':'selected-v1',
        'source_sha256':source_sha,'source_bytes':size,'candidate_sha256':common.sha(output),'candidate_bytes':info.st_size,
        'format':'Q5_K_M','importance_matrix':False,'pruning':False,'real_mail':False,'threads':2,
        'technical_gate':before,'elapsed_seconds':elapsed,'memory_peak_bytes':int((group/'memory.peak').read_text()),
        'memory_events':events,'log_sha256':common.sha(log)})
    print('Private selected Q5 conversion complete.')

if __name__ == '__main__': main()
