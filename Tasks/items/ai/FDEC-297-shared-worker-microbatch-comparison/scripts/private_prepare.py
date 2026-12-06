#!/usr/bin/env python3
"""Prepare and revalidate private shared-worker diagnostic inputs."""
import hashlib
import json
import os
import shutil
import stat
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec297-microbatch-shared-20261206-v2')
OLD = Path('/root/fdec294-q8-worker-20261206')
LONG = Path('/root/fdec282-microbatch-20261205')
OLD_PREPARE_SHA = '71227502bf7fcaec8501a3e9731f452bc069726125cda969e76af6543b47c0d6'
PROBE = Path('Tasks/items/ai/FDEC-294-private-q8-worker-profile-comparison/scripts/worker_probe.rs')
SHIM = Path('crates/core/src/inference/native/shim.cpp')


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def private(path, directory=False):
    info = path.lstat()
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise RuntimeError('invalid private object type')
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid private object ownership or mode')
    if not directory and info.st_nlink != 1:
        raise RuntimeError('linked private object')


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def load_old():
    path = OLD/'prepare.py'
    private(path)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != OLD_PREPARE_SHA:
        raise RuntimeError('prior verifier changed')
    module = types.ModuleType('fdec297_prior_prepare')
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def long_corpus():
    documents = []
    for mode in ('compare-long-baseline', 'compare-long-small'):
        directory = LONG/mode
        private(directory, True)
        paths = [directory/'corpus.json', directory/'verification-before-final.json', directory/'verification-after.json']
        for path in paths:
            private(path)
        before, after = (json.loads(path.read_bytes()) for path in paths[1:])
        digest = sha(paths[0])
        if (before.get('stage') != 'before' or after.get('stage') != 'after'
                or before.get('phase') != 'complete' or after.get('phase') != 'complete'
                or before.get('corpus_sha256') != digest or after.get('corpus_sha256') != digest):
            raise RuntimeError('long corpus verification mismatch')
        corpus = json.loads(paths[0].read_bytes())
        rows = corpus.get('rows', [])
        if (corpus.get('schema') != 'fdec-artificial-safety-smoke/v1'
                or corpus.get('source') != 'newly_invented' or len(rows) != 1
                or rows[0].get('index') != 0 or rows[0].get('group') != 'ordinary'):
            raise RuntimeError('unexpected long invented corpus')
        documents.append((digest, corpus))
    if documents[0] != documents[1]:
        raise RuntimeError('long corpus copies disagree')
    token_path, progress_path = LONG/'token-counts.json', LONG/'comparison-progress.json'
    private(token_path)
    private(progress_path)
    token, progress = json.loads(token_path.read_bytes()), json.loads(progress_path.read_bytes())
    counts = token.get('counts', {}).get('Q8', {})
    if (token.get('phase') != 'complete' or progress.get('phase') != 'complete'
            or token.get('corpus_sha256') != documents[0][0]
            or progress.get('token_report_sha256') != sha(token_path)
            or set(counts) != {'base_encoder','provider_833','provider_1234'}
            or any(type(value) is not int or not 512 < value <= 2048 for value in counts.values())):
        raise RuntimeError('long corpus does not match retained token evidence')
    return documents[0]


def combined_corpus():
    prior = json.loads((OLD/'corpus.json').read_bytes())
    long_digest, long = long_corpus()
    if (prior.get('schema') != 'fdec-artificial-safety-smoke/v1'
            or prior.get('source') != 'newly_invented' or len(prior.get('rows', [])) != 24
            or [row.get('index') for row in prior['rows']] != list(range(24))):
        raise RuntimeError('unexpected short invented corpus')
    row = dict(long['rows'][0])
    row['index'] = 24
    result = dict(prior)
    result['rows'] = [*prior['rows'], row]
    return (json.dumps(result, sort_keys=True, separators=(',', ':'), ensure_ascii=False)+'\n').encode(), long_digest


def expected_shim(original):
    # The protected archive may use CRLF; the private diagnostic copy uses LF.
    original = original.replace(b'\r\n', b'\n')
    replacements = (
        (b'struct Model {', b'struct Model {\n    int fdec297_role = -1;'),
        (b'auto role = [&](llama_adapter_lora *adapter) -> std::unique_ptr<Model> {',
         b'auto role = [&](llama_adapter_lora *adapter, int role_index) -> std::unique_ptr<Model> {'),
        (b'            result->shared = owner;',
         b'            result->shared = owner;\n            result->fdec297_role = role_index;'),
        (b'first = role(owner->first.get());', b'first = role(owner->first.get(), 0);'),
        (b'second = role(owner->second.get());', b'second = role(owner->second.get(), 1);'),
        (b'base_role = role(nullptr);', b'base_role = role(nullptr, 2);'),
        (b'        if (n < 0) return context_limit;\n        if (n == 0 || static_cast<size_t>(n) > capacity) return invalid_input;',
         b'        std::fprintf(stderr, "FDEC297 tokenize role=%d tokens=%d capacity=%zu\\n", model->fdec297_role, n, capacity);\n'
         b'        if (n < 0) return context_limit;\n        if (n == 0 || static_cast<size_t>(n) > capacity) return invalid_input;'),
        (b'        if (n < 0) return context_limit;\n        if (n == 0 || static_cast<size_t>(n) > budget) return invalid_input;',
         b'        std::fprintf(stderr, "FDEC297 security role=%d tokens=%d context=%u ubatch=%u causal=%d\\n", model->fdec297_role, n, model->context_tokens, llama_n_ubatch(model->context.get()), llama_get_causal_attn(model->context.get()) ? 1 : 0);\n'
         b'        if (n < 0) return context_limit;\n        if (n == 0 || static_cast<size_t>(n) > budget) return invalid_input;'),
        (b'        int result = fdec_model_tokenize(handle, input, input_len, tokens.data(), tokens.size(), &count);',
         b'        int result = fdec_model_tokenize(handle, input, input_len, tokens.data(), tokens.size(), &count);\n'
         b'        std::fprintf(stderr, "FDEC297 generation role=%d status=%d tokens=%zu context=%u max=%u ubatch=%u causal=%d\\n", model->fdec297_role, result, count, model->context_tokens, max_tokens, llama_n_ubatch(model->context.get()), llama_get_causal_attn(model->context.get()) ? 1 : 0);'),
        (b'        if (llama_decode(context, batch) != 0) return stopped() ? cancelled : failure;',
         b'        const int decoded = llama_decode(context, batch);\n'
         b'        std::fprintf(stderr, "FDEC297 security_decode role=%d status=%d\\n", model->fdec297_role, decoded);\n'
         b'        if (decoded != 0) return stopped() ? cancelled : failure;'),
        (b'        if (llama_decode(context, llama_batch_get_one(tokens.data(), static_cast<int32_t>(count))) != 0) return stopped() ? cancelled : failure;',
         b'        const int decoded = llama_decode(context, llama_batch_get_one(tokens.data(), static_cast<int32_t>(count)));\n'
         b'        std::fprintf(stderr, "FDEC297 generation_decode role=%d status=%d\\n", model->fdec297_role, decoded);\n'
         b'        if (decoded != 0) return stopped() ? cancelled : failure;'),
    )
    for old, new in replacements:
        if original.count(old) != 1:
            raise RuntimeError('unexpected native source for instrumentation')
        original = original.replace(old, new)
    return original


def expected_probe(original):
    original = original.replace(b'\r\n', b'\n')
    replacements = (
        (b'assert_eq!(rows.len(), 24);', b'assert_eq!(rows.len(), 25);'),
        (b'fdec294_selected_q8_worker_probe', b'fdec297_selected_q8_microbatch_probe'),
        (b'        assert_eq!(row["index"].as_u64(), Some(index as u64));',
         b'        assert_eq!(row["index"].as_u64(), Some(index as u64));\n'
         b'        eprintln!("FDEC297 request index={index}");'),
    )
    for old, new in replacements:
        if original.count(old) != 1:
            raise RuntimeError('unexpected worker source for instrumentation')
        original = original.replace(old, new)
    return original


def verify_source():
    source, prior = ROOT/'source', OLD/'source'
    private(source, True)
    prior_paths = {path.relative_to(prior) for path in prior.rglob('*')}
    source_paths = {path.relative_to(source) for path in source.rglob('*')}
    if prior_paths != source_paths:
        raise RuntimeError('private source inventory changed')
    for rel in prior_paths:
        current, previous = source/rel, prior/rel
        private(current, previous.is_dir())
        if previous.is_dir():
            continue
        expected = previous.read_bytes()
        if rel == PROBE:
            expected = (ROOT/'worker_probe.rs').read_bytes()
        elif rel == SHIM:
            expected = expected_shim(expected)
        if current.read_bytes() != expected:
            raise RuntimeError('private source content changed')


def verify():
    private(ROOT, True)
    private(ROOT/'worker_probe.rs')
    previous = load_old().verify()
    if (ROOT/'worker_probe.rs').read_bytes().replace(b'\r\n', b'\n') != expected_probe((OLD/'source'/PROBE).read_bytes()):
        raise RuntimeError('worker probe does not match scoped instrumentation')
    combined, long_digest = combined_corpus()
    if (ROOT/'corpus.json').read_bytes() != combined:
        raise RuntimeError('combined corpus changed')
    private(ROOT/'corpus.json')
    verify_source()
    return {'prior': previous, 'long_corpus_sha256': long_digest,
            'combined_sha256': hashlib.sha256(combined).hexdigest(),
            'probe_sha256': sha(ROOT/'worker_probe.rs'), 'shim_sha256': sha(ROOT/'source'/SHIM)}


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.argv[1:] != []:
        raise RuntimeError('invalid preparation request')
    private(ROOT, True)
    private(ROOT/'worker_probe.rs')
    prior = load_old()
    prior.load_old().load_common().isolation('fdec297v2-prepare')
    previous = prior.verify()
    combined, _ = combined_corpus()
    if any(os.path.lexists(ROOT/name) for name in ('source', 'corpus.json', 'preparation.json')):
        raise RuntimeError('existing preparation requires reconciliation')
    shutil.copytree(OLD/'source', ROOT/'source', symlinks=False)
    source = ROOT/'source'
    (source/PROBE).write_bytes((ROOT/'worker_probe.rs').read_bytes())
    (source/SHIM).write_bytes(expected_shim((source/SHIM).read_bytes()))
    save(ROOT/'corpus.json', combined)
    current = verify()
    if current['prior'] != previous:
        raise RuntimeError('prior inputs changed during preparation')
    save(ROOT/'preparation.json', json.dumps({'schema':'fdec297-preparation/v1',
         'phase':'complete','test_only':True,'inputs':current}, sort_keys=True).encode())
    print('Private source and 25 invented inputs prepared and checked.')


if __name__ == '__main__':
    main()
