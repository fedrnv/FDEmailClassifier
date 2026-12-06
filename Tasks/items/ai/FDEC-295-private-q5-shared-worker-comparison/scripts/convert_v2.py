#!/usr/bin/env python3
"""Convert one isolated Q5 candidate; all model identities remain private."""
import hashlib
import json
import os
import resource
import signal
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path('/root/fdec295-q5-worker-20261206')
PREVIOUS = Path('/root/fdec294-q8-worker-20261206/prepare.py')
PREVIOUS_SHA = '71227502bf7fcaec8501a3e9731f452bc069726125cda969e76af6543b47c0d6'
QUANT_HELPER_SHA = 'c0ea2b1255fe98cd2e7c068cda7f09ad20fd960bca2085fc8757a565bf562de1'
TECH = Path('/root/fdec-linux-build-20261204/random-qwen.gguf')
TECH_SHA = '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'

def load_previous():
    fd = os.open(PREVIOUS, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        info = os.fstat(file.fileno()); data = file.read(65537)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o077 or len(data) > 65536
            or hashlib.sha256(data).hexdigest() != PREVIOUS_SHA):
        raise RuntimeError('invalid prior verifier')
    module = types.ModuleType('fdec295_prior'); module.__file__ = str(PREVIOUS)
    exec(compile(data, str(PREVIOUS), 'exec'), module.__dict__)
    return module

def verify_inputs(helper, common):
    # Existing read-only cache files can have known pre-existing hard links.
    # Verify their bytes and permissions without mutating any link or source.
    for name, digest in helper.METADATA.items():
        path = helper.ORIGINAL/name; common.private(path)
        if common.sha(path) != digest: raise RuntimeError('metadata changed')
    for digest, size in helper.EXPECTED.values():
        path = helper.CACHE/(digest+'.gguf'); info = common.private(path)
        if info.st_size != size or common.sha(path) != digest: raise RuntimeError('original model changed')
    for name, digest in helper.TOOLS.items():
        path = (helper.BIN/name).resolve(strict=True)
        if path.parent != helper.BIN.resolve(strict=True): raise RuntimeError('tool escaped its directory')
        helper.secure(path)
        if common.sha(path) != digest: raise RuntimeError('quantizer tool changed')

def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(data, file, sort_keys=True, separators=(',', ':'))
        file.flush(); os.fsync(file.fileno())

def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (2 * 1024**3, 2 * 1024**3))
    if os.geteuid() != 0 or sys.version_info[:2] != (3, 13) or sys.argv[1:] != ['technical-v2']:
        raise RuntimeError('invalid conversion request')
    mode = sys.argv[1]
    prior = load_previous(); prior.private(ROOT, True)
    common = prior.load_old().load_common()
    group = common.isolation('fdec295-convert-'+mode)
    before = prior.verify()
    helper_path = Path('/root/fdec267-quantization-20261205/quantize_candidates_v2.py')
    helper = common.module('fdec295_quantizer', helper_path, QUANT_HELPER_SHA)
    verify_inputs(helper, common)
    legacy = common.module('fdec295_legacy', common.LEGACY/'run_case.py', prior.load_old().LEGACY_SHA)
    selected, _, _, _ = legacy.inputs()
    if (selected['base'][1], selected['base'][2]) != helper.EXPECTED['base_encoder']:
        raise RuntimeError('selected base does not match authenticated input')
    info = TECH.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022
            or TECH.resolve(strict=True) != TECH or info.st_size != 15676512 or common.sha(TECH) != TECH_SHA):
        raise RuntimeError('technical fixture changed')
    source, source_sha, size = TECH, TECH_SHA, info.st_size
    output = ROOT/(mode+'-q5.gguf'); log = ROOT/(mode+'-quantizer.log'); report = ROOT/(mode+'-conversion.json')
    if any(os.path.lexists(p) for p in (output, log, report)):
        raise RuntimeError('conversion already attempted; reconcile')
    binary = helper.BIN/'llama-quantize'
    help_result = subprocess.run([str(binary),'--help'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, cwd=helper.BIN,
                                 env={'PATH':'/usr/bin:/bin','LC_ALL':'C'}, timeout=30)
    if help_result.returncode not in (0,1) or len(help_result.stdout) > 65536 or b'Q5_K_M' not in help_result.stdout:
        raise RuntimeError('quantizer format unavailable')
    fd = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    started = time.monotonic()
    with os.fdopen(fd, 'wb') as stream:
        child = subprocess.Popen([str(binary),str(source),str(output),'Q5_K_M','2'],
                                 stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                                 cwd=helper.BIN, env={'PATH':'/usr/bin:/bin','LC_ALL':'C'}, start_new_session=True)
        try: code = child.wait(timeout=600)
        except BaseException:
            if child.poll() is None: os.killpg(child.pid, signal.SIGKILL); child.wait()
            raise
        stream.flush(); os.fsync(stream.fileno())
    elapsed = time.monotonic() - started
    if code != 0: raise RuntimeError('conversion failed; inspect protected log')
    out = prior.private(output)
    if not 0 < out.st_size < size: raise RuntimeError('candidate size invalid')
    if common.sha(source) != source_sha or prior.verify() != before:
        raise RuntimeError('original inputs changed')
    verify_inputs(helper, common)
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')): raise RuntimeError('resource limit event')
    save(report, {'schema':'fdec295-conversion/v1','phase':'complete','mode':mode,
         'source_sha256':source_sha,'source_bytes':size,'candidate_sha256':common.sha(output),
         'candidate_bytes':out.st_size,'format':'Q5_K_M','importance_matrix':False,'pruning':False,
         'real_mail':False,'threads':2,'input_binding':before,'elapsed_seconds':elapsed,
         'memory_peak_bytes':int((group/'memory.peak').read_text()),'memory_events':events,
         'log_sha256':common.sha(log)})
    print('Private Q5 conversion complete:', mode)

if __name__ == '__main__': main()
