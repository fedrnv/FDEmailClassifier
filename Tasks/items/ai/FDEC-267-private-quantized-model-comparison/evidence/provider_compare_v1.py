#!/usr/bin/env python3
"""One isolated, fictional provider comparison. Never prints model output."""
import errno
import hashlib
import json
import os
import resource
import signal
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec267-quantization-20261205')
CACHE = Path('/root/fdec265-full-smoke-20261205/cache')
BIN = ROOT / 'build-inference/bin'
SDK = Path('/root/fdec032-extended-startup-20261205/source/bindings/python/python/fdemailclassifier')
CONTRACT_HASH = '09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c'
MODELS = {
    '833-F16': ('7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734', 1198182240),
    '833-Q8': ('fce4f98e35a8d78aa5edb37c78e188a05e66a2c5c4f84bd9d66c8c1582bb5aad', 639446880),
    '833-Q4': ('b2a80253f7bdb24596db8389ca56132f852e0e4aaa297021021d3a11b01eab89', 396704608),
    '1234-F16': ('af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f', 1198182240),
    '1234-Q8': ('9f00fb865839777e9ef85bf59e4ca4673dcd53f405c7826c354830c804cf72f5', 639446880),
    '1234-Q4': ('731a7d4a952458581cb273f4e378e10a6dc847947cfa973c58d789b88c853108', 396704608),
}
TOOLS = {
    'llama-completion': 'b9684909a9e4ded1032eb89160ccc8ee9720fd38d297a1ff86647a990e3ef4b8',
    'libllama-completion-impl.so': 'd5a5aca7c49350568860cd208ee1c2ec223561b680f5627f2b3928b35f76fc9d',
    'libllama-common.so.1': '53bfde529607770f587bd9f9dcdfe9cd51cd706e921300897e3979c736ecce29',
    'libllama.so.1': 'fc7fa65d973139a1824dafb279e3acadb3d83ff89888051341c1e04443dd492f',
    'libggml-base.so.1': '0c96ff3362b75ffb31e0001ce04d5fd2d5eab0b28e720cc4e6d90598d63e107f',
    'libggml.so.1': 'd541c1f0f21bbbba40c483e488257ddeb86be98c96e3791f92e904ad6fa3178b',
    'libggml-cpu.so.1': '20863cfd939028575cd33afb153250bb9a2f8a5e4fc4bbacad7b3bac5daa73d4',
}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def private(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('private input protection failed')
    if not directory and info.st_nlink != 1:
        raise RuntimeError('unexpected hard link')
    return info


def check_environment(name):
    line = Path('/proc/self/cgroup').read_text().strip()
    if line != '0::/system.slice/fdec267-provider-v2-' + name + '.service':
        raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup') / line[4:]
    if int((group/'memory.max').read_text()) != 4 * 1024**3 or int((group/'memory.swap.max').read_text()) != 0:
        raise RuntimeError('unexpected memory limits')
    quota, period = (group/'cpu.max').read_text().split()
    if quota == 'max' or int(quota) != 2 * int(period) or int((group/'pids.max').read_text()) > 64:
        raise RuntimeError('unexpected CPU or process limits')
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('network namespace is not private')
    for family in (socket.AF_UNIX, socket.AF_INET, socket.AF_INET6):
        try:
            s = socket.socket(family, socket.SOCK_STREAM)
        except OSError as error:
            if error.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                continue
            raise
        s.close()
        raise RuntimeError('network socket available')
    for fd in Path('/proc/self/fd').iterdir():
        try:
            target = os.readlink(fd)
        except FileNotFoundError:
            continue
        if target.startswith('socket:'):
            raise RuntimeError('inherited socket')
    return group


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def child_limits():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (4 * 1024**2, 4 * 1024**2))


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or len(sys.argv) != 2 or sys.argv[1] not in MODELS:
        raise RuntimeError('invalid invocation')
    name = sys.argv[1]
    group = check_environment(name)
    for path in (ROOT, CACHE, BIN, ROOT/'quantized-v1'):
        private(path, directory=True)
    for tool, digest in TOOLS.items():
        path = (BIN/tool).resolve(strict=True)
        if path.parent != BIN.resolve() or sha(path) != digest:
            raise RuntimeError('tool identity mismatch')
        private(path)
    for filename, digest in (
        ('_native.so', '9182e1480b355bde2e4f1e451e68f0dfa2844f5c420e616b2634f4d107c5b0d6'),
        ('__init__.py', '458463181f2cf08602dfeda5c2accce3fd8abe2c53bf1890e6e869eb0f871e47'),
    ):
        if sha(SDK/filename) != digest:
            raise RuntimeError('SDK parser identity mismatch')
    sys.path.insert(0, str(SDK.parent))
    import fdemailclassifier
    if (Path(fdemailclassifier.__file__).resolve() != (SDK/'__init__.py').resolve()
            or Path(fdemailclassifier._native.__file__).resolve() != (SDK/'_native.so').resolve()):
        raise RuntimeError('unexpected SDK parser module')
    parse_result = fdemailclassifier.parse_result
    digest, size = MODELS[name]
    role, kind = name.split('-')
    model = CACHE/(digest+'.gguf') if kind == 'F16' else ROOT/'quantized-v1'/('provider_'+role+'-'+('Q8_0' if kind == 'Q8' else 'Q4_K_M')+'.gguf')
    if private(model).st_size != size or sha(model) != digest:
        raise RuntimeError('model identity mismatch')
    contract = CACHE/(CONTRACT_HASH+'.json')
    private(contract)
    if sha(contract) != CONTRACT_HASH:
        raise RuntimeError('contract identity mismatch')
    system = json.loads(contract.read_text(encoding='utf-8'), object_pairs_hook=unique)['system']
    message = json.dumps({'body':'A fictional meeting is scheduled for Tuesday.', 'subject':'Synthetic meeting'},
                         ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    prompt = (f'<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{message}<|im_end|>\n'
              '<|im_start|>assistant\n<think>\n\n</think>\n\n\n')
    dest = ROOT/'provider-comparison-v1'
    dest.mkdir(mode=0o700, exist_ok=True)
    private(dest, directory=True)
    work = dest/name
    work.mkdir(mode=0o700)
    prompt_path = work/'prompt.txt'
    prompt_path.write_text(prompt, encoding='utf-8')
    output, errors, timing = (work/x for x in ('output.txt', 'errors.txt', 'rss.txt'))
    argv = ['/usr/bin/time', '-f', '%M', '-o', str(timing), str(BIN/'llama-completion'),
            '-m', str(model), '-f', str(prompt_path), '--no-conversation', '--no-escape',
            '--simple-io', '--no-display-prompt', '--no-warmup', '--ctx-size', '2048',
            '--batch-size', '2048', '--ubatch-size', '2048', '--threads', '2',
            '--threads-batch', '2', '--n-gpu-layers', '0', '--samplers', 'temperature',
            '--temp', '0', '--seed', '0', '--predict', '512']
    start = time.monotonic()
    with output.open('xb') as out, errors.open('xb') as err:
        proc = subprocess.Popen(argv, stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                                start_new_session=True, preexec_fn=child_limits, cwd=BIN,
                                env={'PATH':'/usr/bin:/bin', 'LC_ALL':'C'})
        try:
            code = proc.wait(timeout=300)
            timed_out = False
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            code, timed_out = proc.returncode, True
    elapsed = round(time.monotonic()-start, 3)
    raw = output.read_text(encoding='utf-8').strip()
    suffix = '[end of text]'
    if raw.endswith(suffix):
        raw = raw[:-len(suffix)].strip()
    try:
        obj = json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite')))
        valid_object = isinstance(obj, dict)
    except (ValueError, TypeError, UnicodeError):
        valid_object = False
    try:
        parsed = parse_result(raw) if valid_object else None
        valid_schema = parsed is not None
        canonical = json.dumps(parsed, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
        object_hash = hashlib.sha256(canonical).hexdigest() if valid_schema else None
    except (ValueError, TypeError, UnicodeError):
        valid_schema, object_hash = False, None
    events = dict(line.split() for line in (group/'memory.events').read_text().splitlines())
    result = {'name':name, 'exit_code':code, 'timeout':timed_out, 'elapsed_seconds':elapsed,
              'peak_rss_kib':int(timing.read_text().strip()), 'cgroup_peak_bytes':int((group/'memory.peak').read_text()),
              'memory_events':events, 'output_json_object':valid_object, 'output_schema_valid':valid_schema,
              'canonical_output_sha256':object_hash,
              'model_hash_unchanged':sha(model) == digest, 'real_mail':False}
    with (work/'aggregate.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, sort_keys=True, separators=(',', ':'))
    if code != 0 or timed_out or not valid_schema or not result['model_hash_unchanged'] or int(events.get('oom', 0)) or int(events.get('oom_kill', 0)):
        raise RuntimeError('probe failed')
    print('PASS: isolated provider probe; private aggregate saved')


if __name__ == '__main__':
    main()
