#!/usr/bin/env python3
"""One isolated shared-base case; all individual data stays root-private."""
import hashlib
import json
import os
import resource
import stat
import struct
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path('/root/fdec287-shared-quantized-20261206')
COMMON_SHA = 'd485aa7c0f71526fbd2785023c903205af73f4dabab1c0c0a52c5b65d458de34'
LEGACY_SHA = '683d3cc8437e7f23d1426e1081c44fc0d2bc562084c5ddbd5a1df64d2dbfe780'
QUANT_HELPER_SHA = 'c0ea2b1255fe98cd2e7c068cda7f09ad20fd960bca2085fc8757a565bf562de1'
PROGRESS_SHA = '0598e7ce089a762d0c19658f4d4d0a2bc218458fb08b85b5cc2bc1d75bcac82e'
INSPECTION_SHA = 'ea0c18e764c5aeaef75416aaf84ff7f0ea57ab61c67b8b0d69af69744f65561f'
RANDOM_SHA = '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'
PROBE_PROOF_SHA = 'df15ee1741622f4219c7f43d4f74eb9713286a7255d4579a42455c1e5fc5a68f'
PROBE_BINARY_SHA = '436b1dea93742e044d5abd62e481a01763430f4879db55579bd84a4dbcd2ccf1'
TECH_PROOF_SHA = 'df9eadad9cb34e16a87d583f6c5819fcf26c627542424c576ba2b8d55c3c048a'
TECH_INSPECT_SHA = '06d0cd64eaff368bd66cddff98228476e1541847a4a8c43de3570fff9405abdd'
CONTROLLER_SHA = 'c8b202265665486a2c691ce6884723a21f2ba863196dbfbf80b6107ba0037d0e'
QUANT = Path('/root/fdec267-quantization-20261205')


def load_common():
    for path in (Path('/root'), ROOT):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid private bootstrap directory')
    path = ROOT/'common.py'
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or info.st_size > 65536:
            raise RuntimeError('invalid private bootstrap file')
        data = source.read(65537)
    if len(data) != info.st_size or hashlib.sha256(data).hexdigest() != COMMON_SHA:
        raise RuntimeError('private bootstrap changed')
    loaded = types.ModuleType('fdec287_common')
    loaded.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), loaded.__dict__)
    return loaded


common = load_common()


def base_variants(selected):
    for path in (QUANT, QUANT/'quantized-v1'):
        common.private(path, directory=True)
    progress, inspection = QUANT/'progress-quantize-v1.json', QUANT/'inspection-v1.json'
    for path, digest in ((progress, PROGRESS_SHA), (inspection, INSPECTION_SHA)):
        common.private(path)
        if common.sha(path) != digest:
            raise RuntimeError('quantization evidence changed')
    helper = common.module('fdec267_quantizer', QUANT/'quantize_candidates_v2.py', QUANT_HELPER_SHA)
    if (selected['base'][1], selected['base'][2]) != helper.EXPECTED['base_encoder']:
        raise RuntimeError('quantization source differs from signed base')
    evidence = json.loads(progress.read_bytes())
    if evidence.get('phase') != 'complete' or evidence.get('originals_unchanged') is not True or evidence.get('real_mail') is not False or evidence.get('pruning') is not False:
        raise RuntimeError('quantization scope mismatch')
    check = json.loads(inspection.read_bytes())
    if check.get('phase') != 'complete' or check.get('real_mail') is not False:
        raise RuntimeError('GGUF inspection incomplete')
    structure = check['roles']['base_encoder']
    baseline = structure['baseline']
    result = {'f16': selected['base']}
    for name, fmt, file_type, tensor_type in (('q8','Q8_0',7,'Q8_0'),('q4','Q4_K_M',15,'Q4_K')):
        rows = [row for row in evidence['runs'] if row['role'] == 'base_encoder' and row['format'] == fmt]
        if len(rows) != 1:
            raise RuntimeError('missing or ambiguous quantized base')
        row = rows[0]
        candidate = structure['variants'][fmt]
        if any(baseline[key] != candidate[key] for key in ('tokenizer_sha256','architecture','model_config_sha256','tensor_count')) or candidate['file_type'] != file_type or candidate['tensor_types'].get(tensor_type, 0) <= 0:
            raise RuntimeError('quantized base metadata mismatch')
        path = QUANT/'quantized-v1'/('base_encoder-'+fmt+'.gguf')
        info = common.private(path)
        if info.st_size != row['size_bytes'] or common.sha(path) != row['sha256']:
            raise RuntimeError('quantized base identity changed')
        result[name] = (path, row['sha256'], row['size_bytes'])
    return result


def technical_inputs(name):
    name = name.removesuffix('-v2')
    proof = ROOT/'technical-quantization.json'
    common.private(proof)
    if common.sha(proof) != TECH_PROOF_SHA:
        raise RuntimeError('technical quantization evidence changed')
    report = json.loads(proof.read_bytes())
    if report.get('phase') != 'complete' or report.get('source_sha256') != RANDOM_SHA:
        raise RuntimeError('technical quantization incomplete')
    inspection = ROOT/'technical-inspection.json'
    common.private(inspection)
    if common.sha(inspection) != TECH_INSPECT_SHA:
        raise RuntimeError('technical inspection evidence changed')
    inspected = json.loads(inspection.read_bytes())
    if inspected.get('phase') != 'complete' or inspected.get('source_sha256') != RANDOM_SHA:
        raise RuntimeError('technical inspection incomplete')
    if inspected['candidates']['Q8_0']['types'].get('Q8_0', 0) <= 0:
        raise RuntimeError('technical Q8 tensors missing')
    if name == 'tech-f16':
        model = Path('/root/fdec-linux-build-20261204/random-qwen.gguf')
        item = (model, RANDOM_SHA, 15676512)
    else:
        kind = {'tech-q8':'Q8_0', 'tech-q4':'Q4_K_M'}[name]
        entry = report['outputs'][kind]
        inspected_entry = inspected['candidates'][kind]
        if inspected_entry['sha256'] != entry['sha256'] or inspected_entry['size'] != entry['size']:
            raise RuntimeError('technical inspection identity mismatch')
        model = ROOT/('random-'+kind+'.gguf')
        item = (model, entry['sha256'], entry['size'])
        common.private(model)
    if model.stat().st_size != item[2] or common.sha(model) != item[1]:
        raise RuntimeError('technical model changed')
    folder = common.LEGACY/'technical-adapters-v2'
    common.private(folder, directory=True)
    proof_path = common.LEGACY/'technical-adapters-v2.json'
    common.private(proof_path)
    adapters = json.loads(proof_path.read_bytes())
    if adapters.get('phase') != 'complete' or adapters.get('model_sha256') != RANDOM_SHA:
        raise RuntimeError('technical adapter proof changed')
    result = [item]
    for role, expected in (('833','17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3'),
                           ('1234','ef3ce71273e3c9e45ebcdb778a6bd6fd2dfc1f2e403fabe9481dbe3bdf088f45')):
        path = folder/('adapter-'+role+'.gguf')
        info = common.private(path)
        entry = adapters['adapters'][role]
        if entry['sha256'] != expected or info.st_size != entry['size'] or common.sha(path) != expected:
            raise RuntimeError('technical adapter changed')
        result.append((path, expected, info.st_size))
    return result


def technical_corpus(legacy):
    """Verify only the signed prompt and invented corpus; do not read weights."""
    original, old = legacy.ORIGINAL, legacy.OLD
    for path in (original, original/'cache', old):
        common.private(path, directory=True)
    manifest_path = original/'manifest.bin'; common.private(manifest_path)
    raw = manifest_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != legacy.MANIFEST_SHA:
        raise RuntimeError('signed manifest changed')
    manifest = json.loads(raw)
    entries = [row for row in manifest['files'] if row['path'] == 'runtime-contract.json']
    if len(entries) != 1:
        raise RuntimeError('signed prompt ambiguous')
    entry = entries[0]; prompt = original/'cache'/(entry['sha256']+'.json')
    info = common.private(prompt)
    if info.st_size != entry['size'] or common.sha(prompt) != entry['sha256']:
        raise RuntimeError('signed prompt changed')
    corpus, before, after = old/'corpus.json', old/'verification-before-final.json', old/'verification-after.json'
    for path in (corpus,before,after):
        common.private(path)
    b, a = json.loads(before.read_bytes()), json.loads(after.read_bytes())
    if b.get('phase') != 'complete' or a.get('phase') != 'complete' or b['corpus_sha256'] != a['corpus_sha256'] or common.sha(corpus) != b['corpus_sha256']:
        raise RuntimeError('invented corpus changed')
    data = json.loads(corpus.read_bytes()); rows = data.get('rows')
    if data.get('source') != 'newly_invented' or data.get('schema') != 'fdec-artificial-safety-smoke/v1' or not isinstance(rows,list) or len(rows) != 24 or [r.get('index') for r in rows] != list(range(24)):
        raise RuntimeError('invalid invented corpus')
    contract = json.loads(prompt.read_bytes())
    if contract.get('max_new_tokens') != 512 or contract.get('max_prompt_tokens') != 2048 or not isinstance(contract.get('system'),str):
        raise RuntimeError('contract mismatch')
    return rows, contract['system'], b['corpus_sha256']


def verify_technical_gate(corpus_sha):
    parser = common.module('fdec283_aggregate', common.LEGACY/'aggregate.py',
                           '9692a31d0749f5ab2bd162fd9be0b875bbe6b09e194899dae8f7ea51fff7b81c')
    for name in ('tech-f16-v2','tech-q8-v2','tech-q4-v2'):
        report, data, proof = ROOT/(name+'.json'), ROOT/(name+'.bin'), ROOT/(name+'-terminal.json')
        common.private(report); common.private(data); common.private(proof)
        record = json.loads(report.read_bytes())
        unit = 'fdec287-case-v1-'+name
        terminal = json.loads(proof.read_bytes())
        status = terminal.get('status',{})
        if (terminal.get('phase') != 'complete' or terminal.get('unit') != unit
                or terminal.get('controller_sha256') != CONTROLLER_SHA
                or terminal.get('runner_sha256') != common.sha(Path(__file__))
                or terminal.get('report_sha256') != common.sha(report) or terminal.get('output_sha256') != common.sha(data)
                or status.get('ControlGroup') not in ('','/system.slice/'+unit+'.service')
                or tuple(status.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                    != ('loaded','active','exited','success','1','0')):
            raise RuntimeError('technical terminal proof invalid')
        group = Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
        if group.exists():
            events = dict(line.split() for line in (group/'cgroup.events').read_text(encoding='ascii').splitlines())
            if events.get('populated') != '0':
                raise RuntimeError('technical case still running')
        if (record.get('phase') != 'complete' or record.get('mode') != name
                or record.get('adapter_effect_checked') is not True or record.get('real_mail') is not False
                or record.get('probe_sha256') != PROBE_BINARY_SHA or record.get('corpus_sha256') != corpus_sha
                or record.get('unit') != unit or record.get('runner_sha256') != common.sha(Path(__file__))
                or record.get('output_sha256') != common.sha(data)
                or record.get('inputs') != [{'sha256':item[1], 'size':item[2]} for item in technical_inputs(name)]):
            raise RuntimeError('technical preflight binding mismatch')
        parsed = parser.parse_binary(data.read_bytes())
        if any(row['code'] != 0 for row in parsed['records']) or not parser.security_diff(parsed['first'],parsed['last'],32).get('within_0_002'):
            raise RuntimeError('technical preflight failed')
        for role in (0,1):
            reference = parsed['records'][role]
            for repeat in (r for r in parsed['records'][48:] if r['role'] == role):
                if (reference['code'],reference['ended'],reference['raw']) != (repeat['code'],repeat['ended'],repeat['raw']):
                    raise RuntimeError('technical adapter context repeat failed')


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    choices = ('tech-f16-v2','tech-q8-v2','tech-q4-v2','f16','q8','q4')
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or len(sys.argv) != 2 or sys.argv[1] not in choices:
        raise RuntimeError('invalid private case')
    name = sys.argv[1]
    group = common.isolation('fdec287-case-v1-'+name)
    runner = Path(__file__)
    common.private(runner)
    runner_sha = common.sha(runner)
    results = [ROOT/(name+suffix) for suffix in ('.json','.bin','.stderr')]
    if any(os.path.lexists(path) for path in results):
        raise RuntimeError('case already attempted')
    legacy = common.module('fdec283_case', common.LEGACY/'run_case.py', LEGACY_SHA)
    if name.startswith('tech-'):
        rows, system, corpus_sha = technical_corpus(legacy)
        selected = None
        model_inputs = technical_inputs(name)
        mode = 'technical-shared'
    else:
        selected, rows, system, corpus_sha = legacy.inputs()
        verify_technical_gate(corpus_sha)
        variants = base_variants(selected)
        model_inputs = [variants[name], selected['adapter833'], selected['adapter1234']]
        # This identical mode first checks finite base/A/B logits and
        # interleaved repeatability before writing any result records.
        mode = 'technical-shared'
    proof = common.LEGACY/'probe-build-v3.json'
    executable = common.LEGACY/'shared-base-probe-v3'
    for path in (proof, executable):
        common.private(path)
    build = json.loads(proof.read_bytes())
    if (common.sha(proof) != PROBE_PROOF_SHA or build.get('phase') != 'complete'
            or build.get('small_microbatch') is not False or build.get('cuda') is not False
            or build.get('binary_sha256') != PROBE_BINARY_SHA or common.sha(executable) != PROBE_BINARY_SHA):
        raise RuntimeError('native probe changed')
    messages = legacy.normalized_messages(rows)
    corpus = struct.pack('<I', len(messages)) + b''.join(legacy.pack(message) for message in messages)
    fds = []
    started = time.monotonic()
    try:
        for item in model_inputs:
            fds.append(legacy.seal_model(*item))
        corpus_fd = legacy.seal_bytes(corpus, 'fdec287-corpus'); fds.append(corpus_fd)
        system_fd = legacy.seal_bytes(legacy.pack(system.encode('utf-8')), 'fdec287-prompt'); fds.append(system_fd)
        data_fd = os.open(results[1], os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600); fds.append(data_fd)
        err_fd = os.open(results[2], os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        prep = time.monotonic() - started
        try:
            before = time.monotonic()
            command = [str(executable), mode] + [f'/proc/self/fd/{fd}' for fd in fds[:3]] + [str(corpus_fd),str(system_fd),str(data_fd)]
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=err_fd,
                                     pass_fds=tuple(fds), env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'})
            try:
                code = child.wait(timeout=3300)
            except BaseException:
                if child.poll() is None:
                    child.kill(); child.wait()
                raise
            duration = time.monotonic() - before
        finally:
            os.close(err_fd)
    finally:
        for fd in fds:
            os.close(fd)
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if code != 0 or any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')):
        raise RuntimeError('native probe or resource limit failed')
    if name.startswith('tech-'):
        _, _, corpus_after = technical_corpus(legacy)
        after = None
        current = technical_inputs(name)
    else:
        after, _, _, corpus_after = legacy.inputs()
        verify_technical_gate(corpus_after)
        variants_after = base_variants(after)
        current = [variants_after[name],after['adapter833'],after['adapter1234']]
    if (selected != after or model_inputs != current or corpus_sha != corpus_after
            or common.sha(proof) != PROBE_PROOF_SHA or common.sha(executable) != PROBE_BINARY_SHA
            or common.sha(runner) != runner_sha):
        raise RuntimeError('case inputs changed')
    report = {'phase':'complete','mode':name,'real_mail':False,'production_guard_executed':False,
              'adapter_effect_checked':True,
              'unit':'fdec287-case-v1-'+name,'runner_sha256':runner_sha,
              'inputs':[{'sha256':item[1],'size':item[2]} for item in model_inputs],
              'corpus_sha256':corpus_sha,'probe_sha256':build['binary_sha256'],
              'output_sha256':common.sha(results[1]),'model_bytes':model_inputs[0][2],
              'model_and_adapter_bytes':sum(item[2] for item in model_inputs),
              'preparation_seconds':prep,'probe_seconds':duration,
              'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss * 1024,
              'cgroup_peak_bytes':int((group/'memory.peak').read_text()),'memory_events':events}
    common.save(results[0], report)
    print('Private case completed.')


if __name__ == '__main__':
    main()
