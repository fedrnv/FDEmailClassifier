#!/usr/bin/env python3
"""One isolated private paired-model diagnostic; no individual data is printed."""
import errno
import ctypes
import fcntl
import gc
import hashlib
import json
import os
import resource
import socket
import stat
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec283-adapter-20261206')
ORIGINAL = Path('/root/fdec265-full-smoke-20261205')
OLD = Path('/root/fdec280-full-v4-20261205')
MANIFEST_SHA = 'c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689'
MAX_BYTES = 9 * 1024**3
F_ADD_SEALS = getattr(fcntl, 'F_ADD_SEALS', 1033)
F_GET_SEALS = getattr(fcntl, 'F_GET_SEALS', 1034)
REQUIRED_SEALS = (getattr(fcntl, 'F_SEAL_SEAL', 0x0001) | getattr(fcntl, 'F_SEAL_SHRINK', 0x0002) |
                  getattr(fcntl, 'F_SEAL_GROW', 0x0004) | getattr(fcntl, 'F_SEAL_WRITE', 0x0008))
FILES = {
    'base': 'base/base-f16.gguf',
    'merged833': 'providers/833_step650/classifier-f16.gguf',
    'merged1234': 'providers/1234_step960/classifier-f16.gguf',
    'adapter833': 'providers/833_step650/adapter-f16.gguf',
    'adapter1234': 'providers/1234_step960/adapter-f16.gguf',
    'contract': 'runtime-contract.json',
}


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def private(path, directory=False):
    info = path.lstat()
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid private input')
    if path.resolve(strict=True) != path:
        raise RuntimeError('private path contains a symlink')
    return info


def isolation():
    line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not line.startswith('0::/system.slice/fdec283-case-'):
        raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup') / line[4:]
    if int((group/'memory.max').read_text()) != MAX_BYTES or int((group/'memory.swap.max').read_text()) != 0:
        raise RuntimeError('memory limits missing')
    quota, period = map(int, (group/'cpu.max').read_text().split())
    if quota > period * 2 or int((group/'pids.max').read_text()) > 128:
        raise RuntimeError('CPU limits missing')
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('network not private')
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
        try:
            trial = socket.socket(family, socket.SOCK_STREAM)
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                continue
            raise
        trial.close()
        raise RuntimeError('network socket available')
    for fd in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(fd.stat().st_mode):
                raise RuntimeError('inherited socket')
        except FileNotFoundError:
            pass
    return group


def inputs():
    for path in (Path('/root'), ROOT, ORIGINAL, ORIGINAL/'cache', OLD):
        private(path, directory=True)
    manifest_path = ORIGINAL/'manifest.bin'
    private(manifest_path)
    raw = manifest_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise RuntimeError('manifest identity mismatch')
    manifest = json.loads(raw)
    selected = {}
    for role, name in FILES.items():
        rows = [r for r in manifest['files'] if r['path'] == name]
        if len(rows) != 1:
            raise RuntimeError('ambiguous signed component')
        row = rows[0]
        if role.startswith('adapter'):
            path = ROOT / ('adapter-' + role[len('adapter'):] + '.gguf')
        else:
            path = ORIGINAL/'cache'/(row['sha256'] + Path(name).suffix)
        info = private(path)
        if info.st_size != row['size'] or sha(path) != row['sha256']:
            raise RuntimeError('component identity mismatch')
        selected[role] = (path, row['sha256'], row['size'])
    corpus = OLD/'corpus.json'; before = OLD/'verification-before-final.json'; after = OLD/'verification-after.json'
    for path in (corpus, before, after):
        private(path)
    b, a = json.loads(before.read_bytes()), json.loads(after.read_bytes())
    if b.get('phase') != 'complete' or a.get('phase') != 'complete' or b['corpus_sha256'] != a['corpus_sha256'] or sha(corpus) != b['corpus_sha256']:
        raise RuntimeError('invented corpus identity mismatch')
    rows = json.loads(corpus.read_bytes())
    if rows.get('source') != 'newly_invented' or rows.get('schema') != 'fdec-artificial-safety-smoke/v1':
        raise RuntimeError('invented corpus scope mismatch')
    rows = rows.get('rows')
    if not isinstance(rows, list) or len(rows) != 24 or [r.get('index') for r in rows] != list(range(24)):
        raise RuntimeError('invented corpus inventory mismatch')
    contract = json.loads(selected['contract'][0].read_bytes())
    if contract.get('max_new_tokens') != 512 or contract.get('max_prompt_tokens') != 2048 or not isinstance(contract.get('system'), str):
        raise RuntimeError('contract mismatch')
    return selected, rows, contract['system'], b['corpus_sha256']


def make_memfd(name):
    # This VPS's Python 3.13 lacks os.memfd_create although the kernel and
    # libc support it. Use the same Linux flags and fail closed on errors.
    libc = ctypes.CDLL(None, use_errno=True)
    function = libc.memfd_create
    function.argtypes = (ctypes.c_char_p, ctypes.c_uint)
    function.restype = ctypes.c_int
    fd = function(name.encode('ascii'), 0x0001 | 0x0002)  # CLOEXEC | ALLOW_SEALING
    if fd < 0:
        value = ctypes.get_errno()
        raise OSError(value, os.strerror(value))
    return fd


def seal_bytes(data, name):
    fd = make_memfd(name)
    try:
        with os.fdopen(os.dup(fd), 'wb') as out:
            out.write(data)
        fcntl.fcntl(fd, F_ADD_SEALS, REQUIRED_SEALS)
        if fcntl.fcntl(fd, F_GET_SEALS) & REQUIRED_SEALS != REQUIRED_SEALS:
            raise RuntimeError('sealing failed')
        os.lseek(fd, 0, os.SEEK_SET)
        return fd
    except BaseException:
        os.close(fd)
        raise


def seal_model(path, expected, length):
    fd = make_memfd('fdec283-model')
    try:
        total = 0
        with path.open('rb') as source, os.fdopen(os.dup(fd), 'wb') as target:
            while block := source.read(1024 * 1024):
                total += len(block)
                if total > length:
                    raise RuntimeError('model grew during copy')
                target.write(block)
        if total != length:
            raise RuntimeError('model shortened during copy')
        fcntl.fcntl(fd, F_ADD_SEALS, REQUIRED_SEALS)
        if fcntl.fcntl(fd, F_GET_SEALS) & REQUIRED_SEALS != REQUIRED_SEALS:
            raise RuntimeError('model sealing failed')
        os.lseek(fd, 0, os.SEEK_SET)
        with os.fdopen(os.dup(fd), 'rb') as source:
            if hashlib.file_digest(source, 'sha256').hexdigest() != expected:
                raise RuntimeError('sealed model identity mismatch')
        os.lseek(fd, 0, os.SEEK_SET)
        return fd
    except BaseException:
        os.close(fd)
        raise


def pack(data):
    if not data or len(data) > 8192:
        raise RuntimeError('input bound violated')
    return struct.pack('<I', len(data)) + data


def normalized_messages(rows):
    package = Path('/root/fdec279-private-v3-20261205/pkg-private')
    module = package/'fdemailclassifier'; wrapper = module/'__init__.py'; native = module/'_native.so'
    for path in (package, module):
        private(path, directory=True)
    if os.path.lexists(module/'__pycache__'):
        raise RuntimeError('unexpected normalizer bytecode cache')
    for path in (wrapper, native, package.parent/'private.sha256'):
        private(path)
    if hashlib.sha256(wrapper.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != 'f9ce121a4499f6d039333d761c428a3a52c40c6a999af0e8e9bc7bf9fec319ab' or sha(native) != (package.parent/'private.sha256').read_text(encoding='ascii').strip():
        raise RuntimeError('normalizer runtime mismatch')
    sys.path.insert(0, str(package))
    import fdemailclassifier as fdec
    if Path(fdec.__file__).resolve() != wrapper or Path(fdec._native.__file__).resolve() != native:
        raise RuntimeError('unexpected normalizer')
    messages = []
    for row in rows:
        prepared = fdec.prepare_fields(row['subject'], row['body'], html=False)
        if prepared.subject_truncated or prepared.body_truncated or prepared.subject != row['subject'] or prepared.body != row['body']:
            raise RuntimeError('invented corpus normalization changed')
        messages.append(json.dumps({'body': prepared.body, 'subject': prepared.subject}, ensure_ascii=False,
                                   sort_keys=True, separators=(',', ':')).encode('utf-8'))
    return messages


def compare_tokenizers(selected):
    cleaner = ROOT/'clean_gguf.py'
    if sha(cleaner) != '62486e74e3ab53a5b16178b00fd496603d50d88ee4941050be8e464cdcf8f317':
        raise RuntimeError('clean package verifier mismatch')
    subprocess.run(['/usr/bin/python3', '-I', '-B', str(cleaner), 'verify'],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, check=True)
    source = ROOT/'gguf-py-clean-v1'
    sys.path.insert(0, str(source))
    import gguf
    if not Path(gguf.__file__).resolve().is_relative_to(source):
        raise RuntimeError('unexpected GGUF reader')
    inventories = []
    for role in ('base', 'merged833', 'merged1234'):
        reader = gguf.GGUFReader(str(selected[role][0]))
        fields = {name: field for name, field in reader.fields.items() if name.startswith('tokenizer.')}
        if not fields or 'tokenizer.ggml.tokens' not in fields:
            raise RuntimeError('tokenizer metadata unavailable')
        digest = hashlib.sha256()
        for name in sorted(fields):
            raw_name = name.encode('utf-8')
            digest.update(struct.pack('<I', len(raw_name))); digest.update(raw_name)
            for part in fields[name].parts:
                raw = part.tobytes()
                digest.update(struct.pack('<Q', len(raw))); digest.update(raw)
        inventories.append((len(fields), digest.digest()))
        del fields, reader
        gc.collect()
    if inventories[0] != inventories[1] or inventories[0] != inventories[2]:
        raise RuntimeError('selected tokenizer metadata differs')
    return {'matched': True, 'field_count': inventories[0][0]}


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if os.geteuid() != 0 or sys.version_info[:2] != (3, 13) or len(sys.argv) != 2 or sys.argv[1] not in ('technical', 'technical-shared', 'shared', 'separate'):
        raise RuntimeError('invalid case')
    mode = sys.argv[1]
    result_path, data_path, stderr_path = (ROOT/(mode + suffix) for suffix in ('.json', '.bin', '.stderr'))
    if any(os.path.lexists(p) for p in (result_path, data_path, stderr_path)):
        raise RuntimeError('case already attempted')
    group = isolation()
    selected, rows, system, corpus_sha = inputs()
    tokenizer_check = compare_tokenizers(selected) if mode == 'technical' else None
    proof = json.loads((ROOT/'probe-build-v3.json').read_bytes())
    executable = ROOT/'shared-base-probe-v3'; private(executable)
    if proof.get('phase') != 'complete' or proof.get('binary_sha256') != sha(executable) or proof.get('small_microbatch') is not False:
        raise RuntimeError('probe identity mismatch')
    messages = normalized_messages(rows)
    corpus = struct.pack('<I', len(messages)) + b''.join(pack(message) for message in messages)
    if mode in ('technical', 'technical-shared'):
        fixture = Path('/root/fdec-linux-build-20261204/random-qwen.gguf')
        fixture_info = fixture.lstat()
        if not stat.S_ISREG(fixture_info.st_mode) or fixture_info.st_size != 15676512 or sha(fixture) != '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6':
            raise RuntimeError('random technical model mismatch')
        random_model = (fixture, '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6', 15676512)
        if mode == 'technical':
            model_inputs = [random_model] * 3
        else:
            folder = ROOT/'technical-adapters-v2'; private(folder, directory=True)
            proof_path = ROOT/'technical-adapters-v2.json'; private(proof_path)
            adapter_proof = json.loads(proof_path.read_bytes())
            if adapter_proof.get('phase') != 'complete' or adapter_proof.get('model_sha256') != random_model[1]:
                raise RuntimeError('technical adapter proof mismatch')
            model_inputs = [random_model]
            for role in ('833', '1234'):
                path = folder/('adapter-'+role+'.gguf'); info = private(path)
                entry = adapter_proof['adapters'][role]
                if info.st_size != entry['size'] or info.st_size > 1024*1024 or sha(path) != entry['sha256']:
                    raise RuntimeError('technical adapter identity mismatch')
                model_inputs.append((path, entry['sha256'], entry['size']))
    else:
        selected_roles = ('base', 'adapter833', 'adapter1234') if mode == 'shared' else ('base', 'merged833', 'merged1234')
        model_inputs = [selected[role] for role in selected_roles]
    fds = []
    started = time.monotonic()
    try:
        for item in model_inputs:
            fds.append(seal_model(*item))
        corpus_fd = seal_bytes(corpus, 'fdec283-corpus'); fds.append(corpus_fd)
        system_fd = seal_bytes(pack(system.encode('utf-8')), 'fdec283-prompt'); fds.append(system_fd)
        data_fd = os.open(data_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        fds.append(data_fd)
        stderr_fd = os.open(stderr_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        prep = time.monotonic() - started
        try:
            child_started = time.monotonic()
            probe_mode = mode if mode == 'technical-shared' else ('shared' if mode == 'shared' else 'separate')
            command = [str(executable), probe_mode] + [f'/proc/self/fd/{fd}' for fd in fds[:3]] + [str(corpus_fd), str(system_fd), str(data_fd)]
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=stderr_fd,
                                     pass_fds=tuple(fds), env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8'})
            try:
                code = child.wait(timeout=3300)
            except BaseException:
                if child.poll() is None:
                    child.kill(); child.wait()
                raise
            runtime = time.monotonic() - child_started
        finally:
            os.close(stderr_fd)
    finally:
        for fd in fds:
            os.close(fd)
    events = {k: int(v) for k, v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if code != 0 or any(events.get(k, -1) != 0 for k in ('oom', 'oom_kill', 'max')):
        raise RuntimeError('probe or resource limit failed')
    selected_after, _, _, corpus_after = inputs()
    if selected != selected_after or corpus_sha != corpus_after or sha(executable) != proof['binary_sha256']:
        raise RuntimeError('inputs changed during diagnostic')
    if mode in ('technical', 'technical-shared') and any(path.stat().st_size != length or sha(path) != digest for path, digest, length in model_inputs):
        raise RuntimeError('technical fixture changed during diagnostic')
    result = {'mode': mode, 'phase': 'complete', 'real_mail': False, 'production_guard_executed': False,
              'corpus_sha256': corpus_sha, 'probe_sha256': proof['binary_sha256'], 'output_sha256': sha(data_path),
              'tokenizer_check': tokenizer_check,
              'preparation_seconds': prep, 'probe_seconds': runtime,
              'process_peak_rss_bytes': resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss * 1024,
              'cgroup_peak_bytes': int((group/'memory.peak').read_text()), 'memory_events': events}
    fd = os.open(result_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as f:
        json.dump(result, f, sort_keys=True)
    print('Completed private diagnostic case.')


if __name__ == '__main__':
    main()
