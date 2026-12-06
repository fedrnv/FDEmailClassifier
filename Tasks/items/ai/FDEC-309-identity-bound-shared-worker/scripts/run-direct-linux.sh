#!/usr/bin/env bash
# Direct native compatibility on the same public technical CPU fixtures.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec309-identity-worker-20261206
cd "$root/source"
export PATH=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export CARGO_TARGET_DIR="$root/target-qualified" TMPDIR="$root/tmp"
export CMAKE_BUILD_PARALLEL_LEVEL=2 CARGO_BUILD_JOBS=2 LC_ALL=C.UTF-8
export FDEC_TEST_GGUF=/root/fdec-linux-build-20261204/random-qwen.gguf
export FDEC_TEST_LORA_833=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-833.gguf
export FDEC_TEST_LORA_1234=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-1234.gguf
export FDEC_TEST_Q8=/root/fdec287-shared-quantized-20261206/random-Q8_0.gguf
export FDEC_PRIVATE_SHARED_GUARD_FILE=/root/fdec293-shared-worker-20261206/technical-list.txt
features=llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
sha256sum --check "$root/source.sha256"
sha256sum --check "$root/fixtures.sha256"
cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib bound_shared_roles_guard_inputs_and_invalidate_failed_observations -- --ignored --test-threads=1
sha256sum --check "$root/source.sha256"
sha256sum --check "$root/fixtures.sha256"
