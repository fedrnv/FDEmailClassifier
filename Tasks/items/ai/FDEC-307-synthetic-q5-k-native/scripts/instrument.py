#!/usr/bin/env python3
"""Apply a test-only Q5 graph observer to a separate private source copy."""
from pathlib import Path
import sys

ROOT = Path('/root/fdec307-q5k-20261206-v2/source')
SHIM = ROOT/'crates/core/src/inference/native/shim.cpp'
PARENT = ROOT/'crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs'


def once(data, before, after):
    if data.count(before) != 1:
        raise ValueError('unexpected source anchor')
    return data.replace(before,after,1)


def transform_shim(data):
    data = data.replace(b'\r\n',b'\n')
    if b'fdec307_q5_callback' in data or b'fdec307_q5_take_nodes' in data:
        raise ValueError('observer already present')
    before = b'std::atomic<int> shared_decode_calls{0};\n'
    after = before + b'''
// Diagnostic source copy only: count Q5_K matmul nodes observed after compute.
std::atomic<int> fdec307_q5_nodes{0};
bool fdec307_q5_callback(struct ggml_tensor *t, bool ask, void *) {
    const bool match = t && t->op == GGML_OP_MUL_MAT && t->src[0] && t->src[0]->type == GGML_TYPE_Q5_K;
    if (ask) return match;
    if (match) ++fdec307_q5_nodes;
    return true;
}
'''
    data = once(data,before,after)
    before = b'    cp.offload_kqv = gpu != 0;\n'
    after = before + b'''#ifdef FDEC_SHARED_TEST_COUNTERS
    cp.cb_eval = fdec307_q5_callback;
#endif
'''
    data = once(data,before,after)
    before = b'extern "C" __attribute__((visibility("hidden"))) int fdec_shared_test_live(int which) noexcept {\n'
    after = b'''extern "C" __attribute__((visibility("hidden"))) int fdec307_q5_take_nodes() noexcept {
    return fdec307_q5_nodes.exchange(0);
}
''' + before
    return once(data,before,after)


def transform_parent(data):
    data = data.replace(b'\r\n',b'\n')
    if b'FDEC-307-synthetic-q5-k-native/scripts/probe.rs' in data:
        raise ValueError('probe already present')
    before = b'mod worker_tests;\n'
    after = before + b'''\n#[cfg(feature = "synthetic-fixtures")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/../../Tasks/items/ai/FDEC-307-synthetic-q5-k-native/scripts/probe.rs"));
'''
    return once(data,before,after)


def main():
    if sys.argv[1:] or not ROOT.is_dir() or ROOT.resolve(strict=True) != ROOT:
        raise RuntimeError('invalid private source copy')
    for path, transform in ((SHIM,transform_shim),(PARENT,transform_parent)):
        path.write_bytes(transform(path.read_bytes()))


if __name__ == '__main__':
    main()
