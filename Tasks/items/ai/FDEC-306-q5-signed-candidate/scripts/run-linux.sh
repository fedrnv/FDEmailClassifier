#!/usr/bin/env bash
# Focused CPU checks on public random technical fixtures and signed test data.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec306-q5-20261206
cd "$root/source"
export PATH=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export CARGO_TARGET_DIR="$root/target"
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export CMAKE_BUILD_PARALLEL_LEVEL=2 CARGO_BUILD_JOBS=2 LC_ALL=C.UTF-8
export TMPDIR="$root/tmp"
export FDEC_TEST_GGUF=/root/fdec-linux-build-20261204/random-qwen.gguf
export FDEC_TEST_LORA_833=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-833.gguf
export FDEC_TEST_LORA_1234=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-1234.gguf
export FDEC_TEST_Q8=/root/fdec287-shared-quantized-20261206/random-Q8_0.gguf
export FDEC_TEST_Q5=/root/fdec295-q5-worker-20261206/technical-v2-q5.gguf
unset FDEC_PRIVATE_SHARED_GUARD_FILE
features=llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
sha256sum --check "$root/source.sha256"
cargo test --offline --locked --release -p fdemailclassifier-core --no-default-features --lib shared_binding_tests::quantized_tests -- --test-threads=1
cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib q5_shared_roles_open_but_deny_unqualified_operations -- --ignored --test-threads=1
cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib bound_shared_roles_guard_inputs_and_invalidate_failed_observations -- --ignored --test-threads=1
cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib verified_native_bridge_opens_all_profiles_and_retains_budget -- --ignored --test-threads=1
cargo build --offline --locked --release -p fdemailclassifier-core --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch --lib
sha256sum --check "$root/source.sha256"
