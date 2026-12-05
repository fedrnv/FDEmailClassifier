#!/usr/bin/env python3
"""One fixed-input, low-level native provider diagnostic; never handles mail."""
import errno
import fcntl
import hashlib
import json
import os
import resource
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec274-provider-v2-20261205')
ORIGINAL = Path('/root/fdec265-full-smoke-20261205/cache')
QUANTIZED = Path('/root/fdec267-quantization-20261205/quantized-v1')
EVIDENCE = Path('/root/fdec267-quantization-20261205/progress-quantize-v1.json')
EVIDENCE_SHA = '0598e7ce089a762d0c19658f4d4d0a2bc218458fb08b85b5cc2bc1d75bcac82e'
PROMPT_SHA = '09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c'
ORIGINALS = {'provider_833': '7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734',
             'provider_1234': 'af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f'}
TECH_SHA = '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'
MAX_BYTES = 5 * 1024**3
LIBDIR = Path('/root/fdec267-quantization-20261205/build-inference/bin')
LIBRARIES = {
    'libllama.so.1': 'fc7fa65d973139a1824dafb279e3acadb3d83ff89888051341c1e04443dd492f',
    'libggml-base.so.1': '0c96ff3362b75ffb31e0001ce04d5fd2d5eab0b28e720cc4e6d90598d63e107f',
    'libggml.so.1': 'd541c1f0f21bbbba40c483e488257ddeb86be98c96e3791f92e904ad6fa3178b',
    'libggml-cpu.so.1': '20863cfd939028575cd33afb153250bb9a2f8a5e4fc4bbacad7b3bac5daa73d4',
}
GOMP = Path('/usr/lib/x86_64-linux-gnu/libgomp.so.1')


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def verify_backend(probe):
    required = {'avx', 'avx2', 'fma', 'f16c', 'bmi2'}
    cpuinfo = Path('/proc/cpuinfo').read_text(encoding='ascii')
    flagsets = [set(line.split(':', 1)[1].split()) for line in cpuinfo.splitlines() if line.startswith('flags')]
    if not flagsets or any(not required <= flags for flags in flagsets):
        raise RuntimeError('CPU feature unavailable')
    for name, digest in LIBRARIES.items():
        if sha(LIBDIR / name) != digest:
            raise RuntimeError('backend library mismatch')
    if sha(GOMP) != (ROOT / 'libgomp.sha256').read_text(encoding='ascii').strip():
        raise RuntimeError('OpenMP library mismatch')
    expected = {(LIBDIR / name).resolve() for name in LIBRARIES} | {GOMP.resolve()}
    output = subprocess.check_output(['ldd', str(probe)], text=True)
    resolved = set()
    for line in output.splitlines():
        if ' => ' in line:
            target = line.split(' => ', 1)[1].split(' ', 1)[0]
            if target == 'not':
                raise RuntimeError('unresolved runtime library')
            if target.startswith('/'):
                resolved.add(Path(target).resolve())
    if not expected <= resolved:
        raise RuntimeError('unexpected backend resolution')
    return expected


def wait_mapped(process, expected):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            entries = Path(f'/proc/{process.pid}/maps').read_text().splitlines()
        except FileNotFoundError:
            break
        mapped = set()
        for line in entries:
            fields = line.split(maxsplit=5)
            if len(fields) == 6 and fields[5].startswith('/'):
                mapped.add(Path(fields[5]).resolve())
        if expected <= mapped:
            return
        if process.poll() is not None:
            break
        time.sleep(0.01)
    process.kill()
    process.wait()
    raise RuntimeError('expected runtime libraries were not mapped')


def isolation():
    line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not line.startswith('0::/system.slice/fdec274-provider-v2-'):
        raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup') / line[4:]
    if int((group / 'memory.max').read_text()) != MAX_BYTES or int((group / 'memory.swap.max').read_text()) != 0:
        raise RuntimeError('resource limits missing')
    quota, period = map(int, (group / 'cpu.max').read_text().split())
    if quota > period * 2 or int((group / 'pids.max').read_text()) > 64:
        raise RuntimeError('CPU or task limit missing')
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('private network missing')
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
        try:
            trial = socket.socket(family, socket.SOCK_STREAM)
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                continue
            raise
        trial.close()
        raise RuntimeError('socket family not restricted')
    for descriptor in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(descriptor.stat().st_mode):
                raise RuntimeError('inherited socket')
        except FileNotFoundError:
            pass
    return group


def input_identity(role, name):
    if sha(EVIDENCE) != EVIDENCE_SHA:
        raise RuntimeError('conversion evidence mismatch')
    evidence = json.loads(EVIDENCE.read_bytes())
    if evidence.get('pruning') is not False or evidence.get('real_mail') is not False:
        raise RuntimeError('conversion scope mismatch')
    if role == 'technical' and name == 'TECH':
        return Path('/root/fdec-linux-build-20261204/random-qwen.gguf'), TECH_SHA, 15676512, 'technical'
    if role not in ORIGINALS:
        raise RuntimeError('unknown provider')
    if name == 'F16':
        return ORIGINAL / (ORIGINALS[role] + '.gguf'), ORIGINALS[role], 1198182240, 'selected'
    variant = {'Q8': 'Q8_0', 'Q4': 'Q4_K_M'}[name]
    records = [row for row in evidence['runs'] if row['role'] == role and row['format'] == variant]
    if len(records) != 1:
        raise RuntimeError('missing or ambiguous derivative identity')
    row = records[0]
    return QUANTIZED / (role + '-' + variant + '.gguf'), row['sha256'], row['size_bytes'], 'selected'


def sealed_input(path, expected, length, private):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_size != length:
        raise RuntimeError('invalid input file')
    if private and stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('input not private')
    fd = os.memfd_create('fdec274-model', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        with path.open('rb') as source, os.fdopen(os.dup(fd), 'wb') as target:
            total = 0
            while True:
                block = source.read(1024 * 1024)
                if not block:
                    break
                total += len(block)
                if total > length:
                    raise RuntimeError('input grew')
                target.write(block)
        if total != length:
            raise RuntimeError('input shortened')
        seals = fcntl.F_SEAL_SEAL | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_GROW | fcntl.F_SEAL_WRITE
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, seals)
        if fcntl.fcntl(fd, fcntl.F_GET_SEALS) & seals != seals or os.fstat(fd).st_size != length:
            raise RuntimeError('sealing failed')
        os.lseek(fd, 0, os.SEEK_SET)
        with os.fdopen(os.dup(fd), 'rb') as source:
            digest = hashlib.file_digest(source, 'sha256').hexdigest()
        if digest != expected:
            raise RuntimeError('sealed model identity mismatch')
        os.lseek(fd, 0, os.SEEK_SET)
        return fd
    except BaseException:
        os.close(fd)
        raise


def sealed_corpus():
    path = ROOT / 'corpus.bin'
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid private corpus')
    data = path.read_bytes()
    if len(data) > 256 * 1024 or not data.startswith(b'FDCOR01\0'):
        raise RuntimeError('invalid corpus size or marker')
    expected = (ROOT / 'corpus.sha256').read_text(encoding='ascii').strip()
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('corpus identity mismatch')
    fd = os.memfd_create('fdec274-corpus', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        with os.fdopen(os.dup(fd), 'wb') as target:
            target.write(data)
        seals = fcntl.F_SEAL_SEAL | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_GROW | fcntl.F_SEAL_WRITE
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, seals)
        if fcntl.fcntl(fd, fcntl.F_GET_SEALS) & seals != seals:
            raise RuntimeError('corpus sealing failed')
        os.lseek(fd, 0, os.SEEK_SET)
        with os.fdopen(os.dup(fd), 'rb') as source:
            if hashlib.file_digest(source, 'sha256').hexdigest() != expected:
                raise RuntimeError('sealed corpus identity mismatch')
        os.lseek(fd, 0, os.SEEK_SET)
        return fd, expected
    except BaseException:
        os.close(fd)
        raise


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeError('duplicate descriptor key')
        result[key] = value
    return result


def sealed_prompt():
    descriptor = (ORIGINAL / (PROMPT_SHA + '.json')).read_bytes()
    if hashlib.sha256(descriptor).hexdigest() != PROMPT_SHA:
        raise RuntimeError('descriptor mismatch')
    descriptor = json.loads(descriptor, object_pairs_hook=unique_object)
    if descriptor['max_new_tokens'] != 512 or descriptor['max_prompt_tokens'] != 2048:
        raise RuntimeError('descriptor limits mismatch')
    data = descriptor['system'].encode('utf-8')
    if not data or len(data) > 8192:
        raise RuntimeError('invalid system prompt length')
    fd = os.memfd_create('fdec274-prompt', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        with os.fdopen(os.dup(fd), 'wb') as target:
            target.write(data)
        seals = fcntl.F_SEAL_SEAL | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_GROW | fcntl.F_SEAL_WRITE
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, seals)
        if fcntl.fcntl(fd, fcntl.F_GET_SEALS) & seals != seals:
            raise RuntimeError('prompt sealing failed')
        os.lseek(fd, 0, os.SEEK_SET)
        with os.fdopen(os.dup(fd), 'rb') as source:
            if hashlib.file_digest(source, 'sha256').digest() != hashlib.sha256(data).digest():
                raise RuntimeError('sealed prompt mismatch')
        os.lseek(fd, 0, os.SEEK_SET)
        return fd
    except BaseException:
        os.close(fd)
        raise


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if len(sys.argv) != 3 or sys.argv[2] not in ('TECH', 'F16', 'Q8', 'Q4'):
        raise RuntimeError('invalid case')
    role, name = sys.argv[1:]
    if os.geteuid() != 0 or stat.S_IMODE(ROOT.stat().st_mode) != 0o700:
        raise RuntimeError('private root required')
    group = isolation()
    source, expected, length, mode = input_identity(role, name)
    probe = ROOT / 'native-provider-probe'
    if sha(probe) != (ROOT / 'probe.sha256').read_text(encoding='ascii').strip():
        raise RuntimeError('probe identity mismatch')
    if os.environ.get('OMP_NUM_THREADS') != '2' or os.environ.get('OMP_DYNAMIC') != 'FALSE':
        raise RuntimeError('OpenMP limits missing')
    if os.environ.get('LD_LIBRARY_PATH') or os.environ.get('LD_PRELOAD'):
        raise RuntimeError('unexpected dynamic loader overrides')
    libraries = verify_backend(probe)
    case = role + '-' + name
    output = ROOT / (case + '.bin')
    log = ROOT / (case + '.stderr')
    report = ROOT / (case + '.json')
    if output.exists() or log.exists() or report.exists():
        raise RuntimeError('case already attempted')
    started = time.monotonic()
    fd = sealed_input(source, expected, length, name != 'TECH')
    try:
        corpusfd, corpus_digest = sealed_corpus()
        try:
            promptfd = sealed_prompt()
            try:
                outfd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
                try:
                    logfd = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
                    with os.fdopen(logfd, 'wb') as stderr:
                        child = subprocess.Popen([str(probe), f'/proc/self/fd/{fd}', str(outfd), str(corpusfd), str(promptfd), mode],
                                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=stderr,
                                                 pass_fds=(fd, outfd, corpusfd, promptfd))
                        try:
                            wait_mapped(child, libraries)
                            result_code = child.wait(timeout=1800)
                        except BaseException:
                            if child.poll() is None:
                                child.kill()
                                child.wait()
                            raise
                finally:
                    os.close(outfd)
            finally:
                os.close(promptfd)
        finally:
            os.close(corpusfd)
    finally:
        os.close(fd)
    if result_code != 0:
        raise RuntimeError('low-level generator failed')
    verify_backend(probe)
    events = {key: int(value) for key, value in
              (line.split() for line in (group / 'memory.events').read_text().splitlines())}
    if any(events.get(key, -1) != 0 for key in ('oom', 'oom_kill', 'max')):
        raise RuntimeError('memory limit reached')
    if sha(ROOT / 'corpus.bin') != corpus_digest or (ROOT / 'corpus.sha256').read_text(encoding='ascii').strip() != corpus_digest:
        raise RuntimeError('corpus changed during case')
    result = {'role': role, 'format': name, 'inputs': 1 if mode == 'technical' else 16, 'real_mail': False,
              'production_guard_executed': False, 'elapsed_seconds': round(time.monotonic() - started, 3),
              'cgroup_peak_bytes': int((group / 'memory.peak').read_text()), 'memory_events': events,
              'output_sha256': sha(output), 'corpus_sha256': corpus_digest}
    with report.open('x', encoding='ascii') as target:
        json.dump(result, target, sort_keys=True, separators=(',', ':'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
