#!/usr/bin/env python3
"""Private CPU diagnostic; prints metadata, never model output or prompt."""

import hashlib
import json
import os
import resource
import signal
import stat
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path('/root/fdec087-receiver-20261130')
ARCHIVE = ROOT / 'evaluated-classifier.zip'
ENGINE = ROOT / 'toolchains/llama-cpu-build-29b52d/bin/llama-completion'
PROVIDERS = ROOT / 'gguf-probe-selected-20261130/providers'
EXPECTED = {
    '1234_step960': 'af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f',
    '833_step650': '7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734',
}
ENGINE_SHA = 'ce93d6d05f55b3cf132713649b8837063afcf09be0115bc05d5782d9a2d2952e'
MEMORY_BYTES = 4 * 1024**3
WALL_SECONDS = 300


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def secure(path):
    info = path.stat()
    if path.is_symlink() or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('private input permissions are not root-only')


def limits():
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    resource.setrlimit(resource.RLIMIT_FSIZE, (4 * 1024**2, 4 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def main():
    if os.geteuid() != 0:
        raise RuntimeError('must run in the authorized private root environment')
    secure(ARCHIVE)
    if sha(ENGINE) != ENGINE_SHA:
        raise RuntimeError('unexpected CPU executable')
    for name, digest in EXPECTED.items():
        model = PROVIDERS / name / 'classifier-f16.gguf'
        secure(model)
        if sha(model) != digest:
            raise RuntimeError('unexpected selected provider')
    with zipfile.ZipFile(ARCHIVE) as archive:
        manifest = archive.read('evaluated-classifier/manifest.json')
        description = archive.read('evaluated-classifier/classifier.json')
        contract = archive.read('evaluated-classifier/runtime-contract.json')
    for data, expected in (
        (manifest, 'c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689'),
        (description, '5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'),
        (contract, '09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c'),
    ):
        if hashlib.sha256(data).hexdigest() != expected:
            raise RuntimeError('unexpected authenticated metadata')
    system = json.loads(contract)['system']
    message = json.dumps({'body': 'A fictional meeting is scheduled for Tuesday.',
                          'subject': 'Synthetic meeting'},
                         ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    prompt = (f'<|im_start|>system\n{system}<|im_end|>\n'
              f'<|im_start|>user\n{message}<|im_end|>\n'
              '<|im_start|>assistant\n<think>\n\n</think>\n\n')
    # This pinned CLI removes one final LF when reading a prompt file.
    private = Path(tempfile.mkdtemp(prefix='fdec264-provider-probe-', dir=ROOT))
    os.chmod(private, 0o700)
    prompt_file = private / 'prompt.txt'
    prompt_file.write_text(prompt + '\n', encoding='utf-8')
    os.chmod(prompt_file, 0o600)
    summary = []
    for name in ('833_step650', '1234_step960'):
        model = PROVIDERS / name / 'classifier-f16.gguf'
        output, errors, timing = (private / (name + suffix)
                                  for suffix in ('.out', '.err', '.rss'))
        args = ['/usr/bin/time', '-f', '%M', '-o', str(timing), str(ENGINE),
                '-m', str(model), '-f', str(prompt_file), '--no-conversation',
                '--no-escape', '--simple-io', '--no-display-prompt', '--no-warmup',
                '--ctx-size', '2048', '--batch-size', '2048', '--ubatch-size', '2048',
                '--threads', '2', '--threads-batch', '2', '--n-gpu-layers', '0',
                '--samplers', 'temperature', '--temp', '0', '--seed', '0',
                '--predict', '512']
        started = time.monotonic()
        with output.open('xb') as out, errors.open('xb') as err:
            os.chmod(output, 0o600)
            os.chmod(errors, 0o600)
            proc = subprocess.Popen(args, stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                                    preexec_fn=limits, start_new_session=True,
                                    env={'PATH': '/usr/bin:/bin', 'HOME': '/root'})
            try:
                code = proc.wait(timeout=WALL_SECONDS)
                timed_out = False
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                code, timed_out = proc.returncode, True
        data = output.read_bytes()
        try:
            object_response = isinstance(json.loads(data), dict)
        except (ValueError, UnicodeDecodeError):
            object_response = False
        try:
            peak_kib = int(timing.read_text().strip())
        except (OSError, ValueError):
            peak_kib = None
        result = {'provider': name, 'exit_code': code, 'timeout': timed_out,
                  'seconds': round(time.monotonic() - started, 2),
                  'peak_rss_kib': peak_kib, 'output_bytes': len(data),
                  'output_is_json_object': object_response,
                  'model_hash_unchanged': sha(model) == EXPECTED[name]}
        summary.append(result)
        if code != 0 or timed_out or not result['model_hash_unchanged']:
            break
    print(json.dumps({'cpu_only': True, 'memory_limit_bytes': MEMORY_BYTES,
                      'wall_seconds_per_provider': WALL_SECONDS,
                      'engine_hash_unchanged': sha(ENGINE) == ENGINE_SHA,
                      'results': summary}, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
