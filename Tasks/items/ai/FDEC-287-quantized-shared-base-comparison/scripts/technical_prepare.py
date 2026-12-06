#!/usr/bin/env python3
"""Quantize only the known random-weight technical fixture for preflight."""
import json
import hashlib
import os
import resource
import stat
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec287-shared-quantized-20261206')
COMMON_SHA = 'd485aa7c0f71526fbd2785023c903205af73f4dabab1c0c0a52c5b65d458de34'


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

QUANT = Path('/root/fdec267-quantization-20261205')
HELPER_SHA = 'c0ea2b1255fe98cd2e7c068cda7f09ad20fd960bca2085fc8757a565bf562de1'
RANDOM = Path('/root/fdec-linux-build-20261204/random-qwen.gguf')
RANDOM_SHA = '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if os.geteuid() != 0:
        raise RuntimeError('invalid technical preparation')
    common.private(ROOT, directory=True)
    negatives = {'--negative-network': ('fdec287-negative-network-v1', 'network not private'),
                 '--negative-sockets': ('fdec287-negative-sockets-v1', 'network socket available')}
    if len(sys.argv) == 2 and sys.argv[1] in negatives:
        unit, expected = negatives[sys.argv[1]]
        try:
            common.isolation(unit)
        except RuntimeError as error:
            if str(error) == expected:
                print('Expected isolation rejection observed.')
                return
            raise
        raise RuntimeError('isolation-negative probe unexpectedly passed')
    if sys.argv[1:]:
        raise RuntimeError('invalid technical preparation')
    group = common.isolation('fdec287-technical-quantize-v1')
    helper = common.module('fdec267_quantizer', QUANT/'quantize_candidates_v2.py', HELPER_SHA)
    if common.sha(RANDOM) != RANDOM_SHA or RANDOM.stat().st_size != 15676512:
        raise RuntimeError('random fixture changed')
    for name, digest in helper.TOOLS.items():
        if common.sha(helper.BIN/name) != digest:
            raise RuntimeError('quantizer tool changed')
    report_path = ROOT/'technical-quantization.json'
    reserved = [report_path] + [ROOT/('random-'+kind+suffix)
                               for kind in ('Q8_0', 'Q4_K_M') for suffix in ('.gguf', '.log')]
    if any(os.path.lexists(path) for path in reserved):
        raise RuntimeError('technical preparation already attempted')
    outputs = {}
    for kind in ('Q8_0', 'Q4_K_M'):
        output = ROOT/('random-'+kind+'.gguf')
        log = ROOT/('random-'+kind+'.log')
        if os.path.lexists(output) or os.path.lexists(log):
            raise RuntimeError('technical output exists')
        fd = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stderr:
            subprocess.run([str(helper.BIN/'llama-quantize'), str(RANDOM), str(output), kind, '2'],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=stderr,
                           cwd=helper.BIN, env={'PATH':'/usr/bin:/bin', 'LC_ALL':'C.UTF-8'}, timeout=300, check=True)
        info = common.private(output)
        if not 0 < info.st_size < RANDOM.stat().st_size:
            raise RuntimeError('invalid technical output size')
        outputs[kind] = {'sha256': common.sha(output), 'size': info.st_size}
    for name, digest in helper.TOOLS.items():
        if common.sha(helper.BIN/name) != digest:
            raise RuntimeError('quantizer tool changed')
    if common.sha(RANDOM) != RANDOM_SHA:
        raise RuntimeError('random fixture changed')
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k, -1) != 0 for k in ('oom', 'oom_kill', 'max')):
        raise RuntimeError('technical quantization resource failure')
    common.save(report_path, {'phase':'complete', 'source_sha256':RANDOM_SHA, 'outputs':outputs,
                              'memory_events':events, 'memory_peak_bytes':int((group/'memory.peak').read_text())})
    print('Random technical Q8 and Q4 fixtures prepared.')


if __name__ == '__main__':
    main()
