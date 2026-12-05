#!/usr/bin/env python3
"""Isolated synthetic encoder CLI diagnostics; never print feature values."""
import importlib.util
import json
import math
import os
import resource
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec267-quantization-20261205')
HELPER = ROOT/'provider_compare_v1.py'
HELPER_HASH = '1b1c1a181efda52f15bc852645926c774b1b7b79b7654fb7df5b95996e07a387'
ENCODER_HASH = 'a2073e3bd880872de3629baea3c6afc7caa2acfcb941571d719f0484d3b3bd1f'
MODELS = {
    'F16': ('6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e', 1509347328),
    'Q8': ('b4b30f97e5a37d97853378008d2d087dba04956be69e6b142ee612c62605726e', 804753408),
    'Q4': ('95d339390cb46d1be0843dd2be93cc384e167364b619085727dd1833ebe91397', 484219904),
}


def main():
    import hashlib
    os.umask(0o077)
    if os.geteuid() != 0 or len(sys.argv) != 2 or sys.argv[1] not in MODELS:
        raise RuntimeError('invalid invocation')
    with HELPER.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != HELPER_HASH:
            raise RuntimeError('helper identity mismatch')
    spec = importlib.util.spec_from_file_location('fdec267_protected_helper', HELPER)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    kind = sys.argv[1]
    group = helper.check_environment('encoder-'+kind)
    for path in (ROOT, helper.CACHE, helper.BIN, ROOT/'quantized-v1'):
        helper.private(path, directory=True)
    helper.private(HELPER)
    for tool, digest in {**helper.TOOLS, 'llama-embedding':ENCODER_HASH}.items():
        path = (helper.BIN/tool).resolve(strict=True)
        if path.parent != helper.BIN.resolve() or helper.sha(path) != digest:
            raise RuntimeError('tool identity mismatch')
        helper.private(path)
    digest, size = MODELS[kind]
    model = (helper.CACHE/(digest+'.gguf') if kind == 'F16' else
             ROOT/'quantized-v1'/('base_encoder-'+('Q8_0' if kind == 'Q8' else 'Q4_K_M')+'.gguf'))
    if helper.private(model).st_size != size or helper.sha(model) != digest:
        raise RuntimeError('model identity mismatch')
    dest = ROOT/'encoder-comparison-v1'
    dest.mkdir(mode=0o700, exist_ok=True)
    helper.private(dest, directory=True)
    work = dest/kind
    work.mkdir(mode=0o700)
    output, errors, timing = (work/x for x in ('output.txt', 'errors.txt', 'rss.txt'))
    message = json.dumps({'body':'A fictional meeting is scheduled for Tuesday.', 'subject':'Synthetic meeting'},
                         ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    argv = ['/usr/bin/time', '-f', '%M', '-o', str(timing), str(helper.BIN/'llama-embedding'),
            '-m', str(model), '-p', message, '--no-escape', '--no-warmup', '--ctx-size', '2048',
            '--batch-size', '2048', '--ubatch-size', '2048', '--threads', '2', '--threads-batch', '2',
            '--n-gpu-layers', '0', '--pooling', 'mean', '--embd-normalize', '-1', '--embd-output-format', 'array']
    start = time.monotonic()
    with output.open('xb') as out, errors.open('xb') as err:
        proc = subprocess.Popen(argv, stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                                start_new_session=True, preexec_fn=helper.child_limits, cwd=helper.BIN,
                                env={'PATH':'/usr/bin:/bin', 'LC_ALL':'C'})
        try:
            code = proc.wait(timeout=300)
            timed_out = False
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            code, timed_out = proc.returncode, True
    elapsed = round(time.monotonic()-start, 3)
    try:
        obj = json.loads(output.read_text(encoding='utf-8'), parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
        valid = (isinstance(obj, list) and len(obj) == 1 and isinstance(obj[0], list)
                 and len(obj[0]) == 1024 and all(type(x) in (int, float) and math.isfinite(x) for x in obj[0]))
    except (ValueError, UnicodeError):
        valid = False
    events = dict(line.split() for line in (group/'memory.events').read_text().splitlines())
    result = {'name':kind, 'exit_code':code, 'timeout':timed_out, 'elapsed_seconds':elapsed,
              'peak_rss_kib':int(timing.read_text().strip()), 'cgroup_peak_bytes':int((group/'memory.peak').read_text()),
              'memory_events':events, 'finite_1024_vector':valid, 'model_hash_unchanged':helper.sha(model) == digest,
              'real_mail':False}
    with (work/'aggregate.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, sort_keys=True, separators=(',', ':'))
    if code != 0 or timed_out or not valid or not result['model_hash_unchanged'] or int(events.get('oom', 0)) or int(events.get('oom_kill', 0)):
        raise RuntimeError('probe failed')


if __name__ == '__main__':
    main()
