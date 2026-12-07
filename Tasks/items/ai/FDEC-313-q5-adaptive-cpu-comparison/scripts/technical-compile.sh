#!/usr/bin/env bash
# Compile diagnostic instrumentation against public random technical fixtures.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec313-q5-adaptive-v2-20261207
cd "$root/source"
export PATH=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export CMAKE_BUILD_PARALLEL_LEVEL=2 CARGO_BUILD_JOBS=2 LC_ALL=C.UTF-8
export CARGO_TARGET_DIR="$root/target" TMPDIR="$root/tmp"
export FDEC_PRIVATE_SHARED_GUARD_FILE=/root/fdec311-worker-recheck-20261206/technical-guard.txt
sha256sum --check "$root/inputs.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
python3 -I -B - <<'PY'
import importlib.util
from pathlib import Path
script=Path('Tasks/items/ai/FDEC-313-q5-adaptive-cpu-comparison/scripts/overlay.py')
spec=importlib.util.spec_from_file_location('fdec313_overlay', script)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
for path, transform in (
    ('crates/core/src/runtime/selected/shared.rs', module.rust_route),
    ('crates/core/src/inference/native/shim.cpp', module.shim),
    ('crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs', module.include_probe),
):
    target=Path(path)
    target.write_bytes(transform(target.read_bytes()))
PY
sha256sum crates/core/src/runtime/selected/shared.rs crates/core/src/inference/native/shim.cpp \
  crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs \
  Tasks/items/ai/FDEC-313-q5-adaptive-cpu-comparison/scripts/probe.rs \
  Tasks/items/ai/FDEC-313-q5-adaptive-cpu-comparison/scripts/overlay.py > "$root/transformed.sha256"
cargo test --offline --locked --release -p fdemailclassifier-core \
  --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures \
  --lib --no-run
sha256sum --check "$root/transformed.sha256"
sha256sum --check "$root/inputs.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
