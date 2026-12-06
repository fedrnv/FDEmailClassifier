#!/usr/bin/env python3
"""Exercise the isolated random Q5 fixture with two technical adapters."""
import hashlib
import json
import os
import resource
import signal
import stat
import struct
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path('/root/fdec295-q5-worker-20261206')
CONVERTER_SHA = '3ac2930f6832f552670d500c0f9771ce73dbea06bb30099caffbeb4c7b657fdf'
OLD_RUNNER_SHA = '79713841af5872ac4d87ed2ede2a1229e1811a08efb09ff1cdfe8a906c257040'
PARSER_SHA = '9692a31d0749f5ab2bd162fd9be0b875bbe6b09e194899dae8f7ea51fff7b81c'
INSPECTOR_SHA = 'd5bedbd5ec46f33e434c3660a7ff7661bf484be3fbb0abdfeb116e87e84c7eb3'
INSPECT_CONTROLLER_SHA = '3de3bcbe6f68855cc973537f07f6155f17828fb828043249bff0c7b0ba824d4b'
CONVERT_CONTROLLER_SHA = 'd3ed7b91f68fe98b26551f6a73558f153ba7849c956ac2aafda90adc3db38026'

def load_proof(path):
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()

def require_empty(unit):
    group = Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('previous unit still running')

def load_converter():
    info = ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or ROOT.resolve(strict=True) != ROOT:
        raise RuntimeError('invalid private root')
    path = ROOT/'convert_v2.py'; fd = os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info = os.fstat(file.fileno()); data = file.read(65537)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o077
            or len(data) > 65536 or hashlib.sha256(data).hexdigest() != CONVERTER_SHA):
        raise RuntimeError('converter changed')
    module = types.ModuleType('fdec295_converter'); module.__file__ = str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or sys.argv[1:]: raise RuntimeError('invalid technical probe')
    converter = load_converter(); prior = converter.load_previous()
    common = prior.load_old().load_common(); group = common.isolation('fdec295-probe-technical-v2')
    before = prior.verify()
    old = common.module('fdec295_old_runner',common.ROOT/'run_case.py',OLD_RUNNER_SHA)
    legacy = common.module('fdec295_legacy',common.LEGACY/'run_case.py',old.LEGACY_SHA)
    parser = common.module('fdec295_parser',common.LEGACY/'aggregate.py',PARSER_SHA)
    rows, system, corpus_sha = old.technical_corpus(legacy)
    original, adapter_a, adapter_b = old.technical_inputs('tech-f16')
    conversion_path = ROOT/'technical-v2-conversion.json'; conversion_terminal = ROOT/'technical-v2-conversion-terminal.json'
    inspection_path = ROOT/'technical-v2-inspection.json'; inspection_terminal = ROOT/'technical-v2-inspection-terminal.json'
    model = ROOT/'technical-v2-q5.gguf'; conversion_log = ROOT/'technical-v2-quantizer.log'
    for path in (conversion_path,conversion_terminal,inspection_path,inspection_terminal,model,conversion_log): prior.private(path)
    conversion, conversion_sha = load_proof(conversion_path)
    conversion_proof, conversion_proof_sha = load_proof(conversion_terminal)
    inspection, inspection_sha = load_proof(inspection_path)
    terminal, terminal_sha = load_proof(inspection_terminal); state = terminal.get('state',{})
    model_sha = common.sha(model); model_size = model.stat().st_size
    cstate = conversion_proof.get('state',{})
    if (terminal.get('schema') != 'fdec295-inspection-terminal/v1' or terminal.get('phase') != 'complete'
            or terminal.get('unit') != 'fdec295-inspect-technical-v2'
            or tuple(state.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                != ('loaded','active','exited','success','1','0')
            or state.get('ControlGroup') not in ('','/system.slice/fdec295-inspect-technical-v2.service')
            or terminal.get('inspector_sha256') != INSPECTOR_SHA or terminal.get('controller_sha256') != INSPECT_CONTROLLER_SHA
            or terminal.get('report_sha256') != inspection_sha or terminal.get('candidate_sha256') != model_sha
            or inspection.get('schema') != 'fdec295-technical-inspection/v1' or inspection.get('real_mail') is not False
            or inspection.get('phase') != 'complete' or inspection.get('structure_matches') is not True
            or inspection.get('file_type') != 17 or type(inspection.get('q5_k_present')) is not bool
            or not isinstance(inspection.get('tensor_types'),dict)
            or inspection['q5_k_present'] != (inspection['tensor_types'].get('Q5_K',0) > 0)
            or not any(name.startswith('Q') and type(count) is int and count > 0 for name,count in inspection['tensor_types'].items())
            or inspection.get('candidate_sha256') != model_sha or inspection.get('conversion_terminal_sha256') != conversion_proof_sha
            or conversion_proof.get('schema') != 'fdec295-conversion-terminal/v1' or conversion_proof.get('phase') != 'complete'
            or conversion_proof.get('unit') != 'fdec295-convert-technical-v2'
            or tuple(cstate.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                != ('loaded','active','exited','success','1','0')
            or cstate.get('ControlGroup') not in ('','/system.slice/fdec295-convert-technical-v2.service')
            or conversion_proof.get('controller_sha256') != CONVERT_CONTROLLER_SHA
            or conversion_proof.get('converter_sha256') != CONVERTER_SHA or conversion_proof.get('report_sha256') != conversion_sha
            or conversion_proof.get('candidate_sha256') != model_sha
            or conversion.get('schema') != 'fdec295-conversion/v1' or conversion.get('phase') != 'complete'
            or conversion.get('mode') != 'technical-v2' or conversion.get('format') != 'Q5_K_M'
            or conversion.get('real_mail') is not False or conversion.get('pruning') is not False
            or conversion.get('importance_matrix') is not False or conversion.get('input_binding') != before
            or conversion.get('candidate_sha256') != model_sha or conversion.get('candidate_bytes') != model_size
            or conversion.get('log_sha256') != common.sha(conversion_log)
            or conversion.get('source_sha256') != original[1] or conversion.get('source_bytes') != original[2]):
        raise RuntimeError('technical inspection proof mismatch')
    for mode in ('conversion','inspection'):
        if os.path.lexists(ROOT/('technical-v2-'+mode+'-uncertain.json')): raise RuntimeError('previous start requires reconciliation')
    for unit in ('fdec295-convert-technical-v2','fdec295-inspect-technical-v2'): require_empty(unit)
    model_inputs = [(model,conversion['candidate_sha256'],conversion['candidate_bytes']),adapter_a,adapter_b]
    proof = common.LEGACY/'probe-build-v3.json'; executable = common.LEGACY/'shared-base-probe-v3'
    for path in (proof,executable): prior.private(path)
    build = json.loads(proof.read_bytes())
    if (common.sha(proof) != old.PROBE_PROOF_SHA or build.get('phase') != 'complete'
            or build.get('small_microbatch') is not False or build.get('cuda') is not False
            or build.get('binary_sha256') != old.PROBE_BINARY_SHA or common.sha(executable) != old.PROBE_BINARY_SHA):
        raise RuntimeError('native technical probe changed')
    output = ROOT/'technical-v2-probe.bin'; log = ROOT/'technical-v2-probe.stderr'; report = ROOT/'technical-v2-probe.json'
    if any(os.path.lexists(p) for p in (output,log,report)): raise RuntimeError('probe already attempted; reconcile')
    messages = legacy.normalized_messages(rows)
    corpus = struct.pack('<I',len(messages)) + b''.join(legacy.pack(message) for message in messages)
    fds = []; started = time.monotonic()
    try:
        for item in model_inputs: fds.append(legacy.seal_model(*item))
        corpus_fd = legacy.seal_bytes(corpus,'fdec295-corpus'); fds.append(corpus_fd)
        system_fd = legacy.seal_bytes(legacy.pack(system.encode('utf-8')),'fdec295-prompt'); fds.append(system_fd)
        data_fd = os.open(output,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600); fds.append(data_fd)
        err_fd = os.open(log,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        try:
            command = [str(executable),'technical-shared'] + [f'/proc/self/fd/{fd}' for fd in fds[:3]] + [str(corpus_fd),str(system_fd),str(data_fd)]
            child = subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=err_fd,
                                     pass_fds=tuple(fds),env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'},start_new_session=True)
            try: code = child.wait(timeout=600)
            except BaseException:
                if child.poll() is None: os.killpg(child.pid,signal.SIGKILL); child.wait()
                raise
            os.fsync(err_fd); os.fsync(data_fd)
        finally: os.close(err_fd)
    finally:
        for fd in fds: os.close(fd)
    if code != 0: raise RuntimeError('technical native probe failed')
    prior.private(output); prior.private(log)
    parsed = parser.parse_binary(output.read_bytes())
    if any(row['code'] != 0 for row in parsed['records']) or not parser.security_diff(parsed['first'],parsed['last'],32).get('within_0_002'):
        raise RuntimeError('technical probe results invalid')
    for role in (0,1):
        first = parsed['records'][role]
        for repeat in (r for r in parsed['records'][48:] if r['role'] == role):
            if (first['code'],first['ended'],first['raw']) != (repeat['code'],repeat['ended'],repeat['raw']):
                raise RuntimeError('technical adapter context repeat failed')
    _, _, corpus_after = old.technical_corpus(legacy)
    if (corpus_after != corpus_sha or prior.verify() != before or common.sha(model) != model_sha
            or common.sha(conversion_path) != conversion_sha or common.sha(conversion_terminal) != conversion_proof_sha
            or common.sha(inspection_path) != inspection_sha or common.sha(inspection_terminal) != terminal_sha
            or common.sha(conversion_log) != conversion['log_sha256']
            or common.sha(executable) != old.PROBE_BINARY_SHA
            or old.technical_inputs('tech-f16') != [original,adapter_a,adapter_b]):
        raise RuntimeError('technical probe inputs changed')
    for unit in ('fdec295-convert-technical-v2','fdec295-inspect-technical-v2'): require_empty(unit)
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')): raise RuntimeError('resource limit event')
    converter.save(report,{'schema':'fdec295-technical-probe/v1','phase':'complete','real_mail':False,
        'production_guard_executed':False,'adapter_effect_checked':True,'native_probe_sha256':old.PROBE_BINARY_SHA,
        'fixture_tensor_types':inspection['tensor_types'],'fixture_q5_k_present':inspection['q5_k_present'],
        'completed_records':sum(row['ended'] == 1 for row in parsed['records']),
        'unfinished_records':sum(row['ended'] == 0 for row in parsed['records']),
        'candidate_sha256':conversion['candidate_sha256'],'inspection_terminal_sha256':terminal_sha,
        'corpus_sha256':corpus_sha,'inputs':[{'sha256':item[1],'size':item[2]} for item in model_inputs],
        'output_sha256':common.sha(output),'log_sha256':common.sha(log),'elapsed_seconds':time.monotonic()-started,
        'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss*1024,
        'memory_peak_bytes':int((group/'memory.peak').read_text()),'memory_events':events})
    print('Technical Q5 native adapter probe completed.')

if __name__ == '__main__': main()
