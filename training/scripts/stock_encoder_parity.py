"""CPU-only parity diagnostic for a pinned public stock Qwen encoder.

Inputs are fixed artificial strings; no corpus or trained specialist is read.
Reference vectors stay in the operator's private directory, not in Git.
"""
import argparse
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'baseline'))
from local_model import verify_snapshot  # noqa: E402

EXPECTED_GGUF = '6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e'
CASES = ({'subject': 'synthetic', 'body': 'example'},
         {'subject': 'synthetic', 'body': 'alpha ' * 150})
TOLERANCE = 0.02


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def verify_inputs(stock, gguf):
    trusted_path(stock, directory=True)
    trusted_path(gguf)
    profile = verify_snapshot(stock)
    if (profile['model_id'] != 'Qwen/Qwen3-0.6B'
            or profile['revision'] != 'c1899de289a04d12100db370d81485cdf75e47ca'
            or gguf.is_symlink() or not gguf.is_file()
            or gguf.stat().st_size != 1509347328 or sha256_file(gguf) != EXPECTED_GGUF):
        raise ValueError('input identity mismatch')


def input_text(case):
    return json.dumps(case, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def trusted_path(path, *, directory=False):
    if not path.is_absolute():
        raise ValueError('absolute private path required')
    current = Path('/')
    parts = path.parts[1:]
    for index, part in enumerate(parts):
        if part in ('.', '..'):
            raise ValueError('invalid private path')
        current /= part
        value = current.lstat()
        if stat.S_ISLNK(value.st_mode) or value.st_uid not in (0, os.geteuid()):
            raise ValueError('untrusted private path')
        if index < len(parts) - 1 and (not stat.S_ISDIR(value.st_mode) or value.st_mode & 0o022):
            raise ValueError('untrusted private parent')
    value = path.stat()
    if directory:
        if not stat.S_ISDIR(value.st_mode) or value.st_uid != os.geteuid() or value.st_mode & 0o077:
            raise ValueError('owner-only directory required')
    elif not stat.S_ISREG(value.st_mode) or value.st_uid != os.geteuid() or value.st_mode & 0o077:
        raise ValueError('owner-only file required')


def write_private(path, value):
    trusted_path(path.parent, directory=True)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as output:
        json.dump(value, output, allow_nan=False, separators=(',', ':'))


def make_reference(stock, gguf, output):
    verify_inputs(stock, gguf)
    # The official CPU wheel carries a local +cpu version suffix; require
    # the exact base version and a CPU-only build rather than rejecting it.
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    if (importlib.metadata.version('transformers') != '5.23.0'
            or importlib.metadata.version('torch') not in ('2.15.0', '2.15.0+cpu')
            or torch.version.cuda is not None):
        raise ValueError('unsupported CPU runtime')
    torch.set_num_threads(1)
    torch.manual_seed(0)
    torch.use_deterministic_algorithms(True)
    tokenizer = AutoTokenizer.from_pretrained(str(stock), local_files_only=True, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(
        str(stock), local_files_only=True, trust_remote_code=False,
        use_safetensors=True, dtype=torch.float32).to('cpu').eval()
    if model.config.model_type != 'qwen3':
        raise ValueError('unsupported stock model')
    verify_inputs(stock, gguf)
    cases = []
    for index, case in enumerate(CASES):
        ids = tokenizer.encode(input_text(case), add_special_tokens=False)
        if not 1 <= len(ids) <= 2048 or (index == 1 and len(ids) <= 128):
            raise ValueError('unexpected tokenizer length')
        tokens = torch.tensor([ids], dtype=torch.long, device='cpu')
        with torch.inference_mode():
            hidden = model.model(input_ids=tokens, use_cache=False).last_hidden_state
            features = hidden[0, -128:, :].float().mean(dim=0)
            features = features / torch.sqrt((features * features).mean()).clamp(min=1e-8)
        values = features.tolist()
        if len(values) != 1024 or not all(math.isfinite(x) for x in values):
            raise ValueError('invalid reference features')
        cases.append({'tokens': ids, 'features': values})
    verify_inputs(stock, gguf)
    write_private(output, {'schema': 'fdec-stock-encoder-parity-reference/v1',
                          'script_sha256': sha256_file(Path(__file__)),
                          'gguf_sha256': EXPECTED_GGUF, 'cases': cases})
    print('reference: 2 synthetic inputs, finite 1024-dimensional features')
    print('reference_sha256:', sha256_file(output))


def compare(stock, gguf, reference_path, executable, reference_sha, native_sha):
    verify_inputs(stock, gguf)
    trusted_path(reference_path)
    trusted_path(executable)
    if (reference_path.stat().st_size > 100000 or sha256_file(reference_path) != reference_sha
            or sha256_file(executable) != native_sha):
        raise ValueError('diagnostic identity mismatch')
    reference = json.loads(reference_path.read_text(encoding='utf-8'))
    if (type(reference) is not dict or set(reference) != {'schema', 'script_sha256', 'gguf_sha256', 'cases'}
            or reference['schema'] != 'fdec-stock-encoder-parity-reference/v1'
            or reference['script_sha256'] != sha256_file(Path(__file__))
            or reference['gguf_sha256'] != EXPECTED_GGUF
            or type(reference['cases']) is not list or len(reference['cases']) != len(CASES)):
        raise ValueError('invalid reference')
    reports = []
    for index, case in enumerate(CASES):
        def limit_output():
            resource.setrlimit(resource.RLIMIT_FSIZE, (200000, 200000))
        with tempfile.TemporaryFile() as output:
            subprocess.run([str(executable), str(gguf), str(index)], stdout=output,
                           stderr=subprocess.DEVNULL, timeout=300, check=True,
                           preexec_fn=limit_output)
            if output.tell() > 200000:
                raise ValueError('native output too large')
            output.seek(0)
            actual = json.load(output)
        expected = reference['cases'][index]
        if (actual['tokens'] != expected['tokens'] or len(actual['features']) != 1024
                or len(expected['features']) != 1024):
            raise ValueError('token or feature shape mismatch')
        pairs = list(zip(actual['features'], expected['features']))
        if not all(type(a) in (float, int) and type(b) in (float, int)
                   and math.isfinite(a) and math.isfinite(b) for a, b in pairs):
            raise ValueError('nonfinite feature')
        errors = [abs(a - b) for a, b in pairs]
        reports.append({'case': index, 'tokens': len(actual['tokens']),
                        'max_absolute_error': max(errors),
                        'mean_absolute_error': sum(errors) / len(errors),
                        'over_tolerance': sum(x > TOLERANCE for x in errors)})
    verify_inputs(stock, gguf)
    if sha256_file(reference_path) != reference_sha or sha256_file(executable) != native_sha:
        raise ValueError('diagnostic identity changed')
    print(json.dumps({'tolerance': TOLERANCE, 'cases': reports}, sort_keys=True))
    if any(item['over_tolerance'] for item in reports):
        raise ValueError('feature tolerance exceeded')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=('reference', 'compare'))
    parser.add_argument('--stock', type=Path, required=True)
    parser.add_argument('--gguf', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--native', type=Path)
    parser.add_argument('--native-sha256')
    parser.add_argument('--reference-sha256')
    args = parser.parse_args()
    if args.phase == 'reference':
        make_reference(args.stock, args.gguf, args.reference)
    elif args.native is not None and args.native_sha256 and args.reference_sha256:
        compare(args.stock, args.gguf, args.reference, args.native, args.reference_sha256, args.native_sha256)
    else:
        parser.error('compare requires --native')


if __name__ == '__main__':
    main()
