#!/bin/sh
set -eu
umask 077
ROOT=/root/fdec279-private-v3-20261205
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export CARGO_TARGET_DIR="$ROOT/test-target"
export FDEC_PRIVATE_GUARD_FILE="$ROOT/private-guard.txt"
export FDEC_PRIVATE_TEST_DIR=/root/fdec267-quantization-20261205/quantized-v1
export PATH="$CARGO_HOME/bin:/usr/local/bin:/usr/bin:/bin"
cd "$ROOT/source"
cargo test --offline --locked --release -p fdemailclassifier-core --features llama-cpp-avx2 private_quantized_guards_reject_markers_and_wrong_purpose -- --ignored --nocapture
