#!/usr/bin/env python3
"""Create bounded private Q8/Q4 copies; never emit weights or model output."""
import errno
import hashlib
import json
import os
import resource
import shutil
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec267-quantization-20261205')
ORIGINAL = Path('/root/fdec265-full-smoke-20261205')
CACHE = ORIGINAL / 'cache'
BIN = ROOT / 'build-v2/bin'
EXPECTED = {
    'provider_833': ('7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734', 1198182240),
    'provider_1234': ('af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f', 1198182240),
    'base_encoder': ('6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e', 1509347328),
}
TOOLS = {
    'llama-quantize': '802f664aad55a12582d6d3796b7a1611bed79fe63513b2f551d5c1eb88b74fcc',
    'libllama-quantize-impl.so': '38c23bfe48405823db91f575f458ca214ca51bb72efb260f123d9dae295c02c3',
    'libllama-common.so.1': 'a9aa1a1d9d863cc7fa5512b43334edec0e861add2eeeb510dcd6b9215fb9564f',
    'libllama.so.1': '501622885ff35e0a8cf8e47ef19bd0232c3fa746d1a79d25ec247f1ff389430b',
    'libggml-base.so.1': '0c96ff3362b75ffb31e0001ce04d5fd2d5eab0b28e720cc4e6d90598d63e107f',
    'libggml.so.1': 'f7db22d07cae8336358ef22e145091d2b07656189dd6399f1ac38a2f422b9e02',
    'libggml-cpu.so.1': 'fcc3ad5181f7225343b4024380c57dc9a9a1b574c94e117981f5d70f8491e1e7',
}
METADATA = {'manifest.bin':'c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689',
            'description.bin':'5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'}


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def secure(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('private file protection failed')
    if not directory and info.st_nlink != 1:
        raise RuntimeError('unexpected hard link')
    return info


def limits():
    line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not line.startswith('0::/system.slice/fdec267-quantize-'):
        raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup') / line[4:]
    memory = int((group/'memory.max').read_text(encoding='ascii'))
    swap = int((group/'memory.swap.max').read_text(encoding='ascii'))
    if memory > 6 * 1024**3 or memory < 1024**3 or swap != 0:
        raise RuntimeError('unexpected memory limits')
    cpu = (group/'cpu.max').read_text(encoding='ascii').split()
    if len(cpu) != 2 or cpu[0] == 'max' or int(cpu[0]) > 2 * int(cpu[1]):
        raise RuntimeError('unexpected CPU limit')
    pids = (group/'pids.max').read_text(encoding='ascii').strip()
    if pids == 'max' or int(pids) > 64:
        raise RuntimeError('unexpected process limit')
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('network namespace is not private')
    for family in (socket.AF_UNIX, socket.AF_INET, socket.AF_INET6):
        try:
            candidate = socket.socket(family, socket.SOCK_STREAM)
        except OSError as error:
            if error.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                continue
            raise
        candidate.close()
        raise RuntimeError('network socket available')
    for descriptor in Path('/proc/self/fd').iterdir():
        try:
            target = os.readlink(descriptor)
        except FileNotFoundError:
            continue
        if target.startswith('socket:'):
            raise RuntimeError('inherited socket')
    return group, memory


def save(value):
    tmp = ROOT/'progress-quantize-v1.tmp'
    with tmp.open('w', encoding='ascii') as out:
        json.dump(value, out, sort_keys=True, separators=(',', ':'))
        out.flush()
        os.fsync(out.fileno())
    os.replace(tmp, ROOT/'progress-quantize-v1.json')


def check_inputs():
    for name, digest in METADATA.items():
        path = ORIGINAL/name
        secure(path)
        if sha(path) != digest:
            raise RuntimeError('metadata mismatch')
    for role, (digest, size) in EXPECTED.items():
        path = CACHE/(digest+'.gguf')
        info = secure(path)
        if info.st_size != size or sha(path) != digest:
            raise RuntimeError('input identity mismatch')
    for name, digest in TOOLS.items():
        path = (BIN/name).resolve(strict=True)
        if path.parent != BIN.resolve():
            raise RuntimeError('tool escaped protected directory')
        secure(path)
        if sha(path) != digest:
            raise RuntimeError('tool identity mismatch')


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (2 * 1024**3, 2 * 1024**3))
    if os.geteuid() != 0:
        raise RuntimeError('unexpected user')
    for path in (ROOT, ORIGINAL, CACHE, BIN):
        secure(path, directory=True)
    group, memory = limits()
    if shutil.disk_usage(ROOT).free < 8 * 1024**3:
        raise RuntimeError('insufficient free disk space')
    if sys.argv[1:] == ['--preflight']:
        check_inputs()
        probe = subprocess.run([str(BIN/'llama-quantize'), '--help'], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, check=False, timeout=30, cwd=BIN,
                               env={'PATH':'/usr/bin:/bin', 'LC_ALL':'C'})
        if (probe.returncode not in (0, 1) or len(probe.stdout) > 65536
                or b'usage:' not in probe.stdout or b'Q8_0' not in probe.stdout or b'Q4_K_M' not in probe.stdout):
            raise RuntimeError('quantizer startup failed')
        print('PASS: protected inputs, bounded environment and isolated quantizer startup')
        return 0
    if sys.argv[1:]:
        raise RuntimeError('unsupported argument')
    destination = ROOT/'quantized-v1'
    if destination.exists() or (ROOT/'progress-quantize-v1.json').exists():
        raise RuntimeError('attempt already exists')
    result = {'phase':'identity_check', 'memory_max_bytes':memory, 'real_mail':False,
              'pruning':False, 'importance_matrix':False, 'runs':[]}
    save(result)
    try:
        check_inputs()
        destination.mkdir(mode=0o700)
        for role, (digest, _) in EXPECTED.items():
            for kind in ('Q8_0', 'Q4_K_M'):
                result.update(phase='quantizing', role=role, format=kind)
                save(result)
                output = destination/(role+'-'+kind+'.gguf')
                log = destination/(role+'-'+kind+'.log')
                started = time.monotonic()
                before = resource.getrusage(resource.RUSAGE_CHILDREN)
                with log.open('xb') as stream:
                    subprocess.run([str(BIN/'llama-quantize'), str(CACHE/(digest+'.gguf')),
                                    str(output), kind, '2'], stdout=stream, stderr=subprocess.STDOUT,
                                   check=True, timeout=600, cwd=BIN,
                                   env={'PATH':'/usr/bin:/bin', 'LC_ALL':'C'})
                after = resource.getrusage(resource.RUSAGE_CHILDREN)
                info = secure(output)
                if not 0 < info.st_size < EXPECTED[role][1]:
                    raise RuntimeError('invalid output size')
                result['runs'].append({'role':role, 'format':kind, 'size_bytes':info.st_size,
                    'sha256':sha(output), 'elapsed_seconds':round(time.monotonic()-started, 3),
                    'cpu_seconds':round(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime, 3)})
                save(result)
        result['phase'] = 'postcheck'
        save(result)
        check_inputs()
        result['originals_unchanged'] = True
        result['memory_peak_bytes'] = int((group/'memory.peak').read_text(encoding='ascii'))
        result['memory_events'] = dict(line.split() for line in (group/'memory.events').read_text(encoding='ascii').splitlines())
        if int(result['memory_events'].get('oom', '0')) or int(result['memory_events'].get('oom_kill', '0')):
            raise RuntimeError('cgroup memory failure')
        result['phase'] = 'complete'
        save(result)
        return 0
    except BaseException as error:
        result.update(phase='failed', failure_type=type(error).__name__)
        save(result)
        raise


if __name__ == '__main__':
    sys.exit(main())
