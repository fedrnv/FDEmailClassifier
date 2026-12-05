#!/bin/sh
set -eu
umask 077
ROOT=/root/fdec279-private-v3-20261205
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export CARGO_TARGET_DIR="$ROOT/test-target"
export FDEC_PRIVATE_GUARD_FILE="$ROOT/private-guard.txt"
export FDEC_PRIVATE_TEST_GGUF=/root/fdec267-quantization-20261205/quantized-v1/provider_833-Q8_0.gguf
export PATH="$CARGO_HOME/bin:/usr/local/bin:/usr/bin:/bin"
cp "$ROOT/tests.rs" "$ROOT/source/crates/core/src/inference/tests.rs"
cd "$ROOT/source/crates/core"
rustc --edition 2024 build.rs -o "$ROOT/build-script-check"
rustc --edition 2024 --test src/inference/private_guard_build.rs -o "$ROOT/parser-test"
"$ROOT/parser-test"
/usr/bin/python3 -B "$ROOT/test_build_inputs.py"
cd "$ROOT/source"
cargo test --offline --locked --release -p fdemailclassifier-core --features llama-cpp-avx2 private_guard_identity_is_exact_role_bound_and_cannot_override_originals -- --nocapture
cargo test --offline --locked --release -p fdemailclassifier-core --features llama-cpp-avx2 private_qualified_file_without_seals_cannot_use_the_guard -- --ignored --nocapture
