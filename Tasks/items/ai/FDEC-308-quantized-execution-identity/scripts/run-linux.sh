#!/usr/bin/env bash
# Offline CPU checks using only synthetic signed records and public fixtures.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec308-identity-20261206
cd "$root/source"
export PATH=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export CARGO_TARGET_DIR="$root/target"
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export CMAKE_BUILD_PARALLEL_LEVEL=2 CARGO_BUILD_JOBS=2 LC_ALL=C.UTF-8
export TMPDIR="$root/tmp"
unset FDEC_PRIVATE_SHARED_GUARD_FILE
sha256sum --check "$root/source.sha256"
cargo test --offline --locked --release -p fdemailclassifier-core --no-default-features --lib shared_binding_tests -- --test-threads=1
cargo test --offline --locked --release -p fdemailclassifier-core --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures --lib shared_binding_tests::quantized_identity_tests -- --test-threads=1
cargo build --offline --locked --release -p fdemailclassifier-core --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch --lib
sha256sum --check "$root/source.sha256"
