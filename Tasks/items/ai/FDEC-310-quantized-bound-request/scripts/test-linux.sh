#!/usr/bin/env bash
# Offline checks on public random technical fixtures and synthetic signed uses.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec310-bound-20261206
mode=${1:-all}
[[ "$mode" == all || "$mode" == recovered-profile ]] || exit 2
cd "$root/source"
export PATH=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export CMAKE_BUILD_PARALLEL_LEVEL=2 CARGO_BUILD_JOBS=2 LC_ALL=C.UTF-8
export TMPDIR="$root/tmp"
export FDEC_TEST_GGUF=/root/fdec-linux-build-20261204/random-qwen.gguf
export FDEC_TEST_LORA_833=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-833.gguf
export FDEC_TEST_LORA_1234=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-1234.gguf
export FDEC_TEST_Q8=/root/fdec287-shared-quantized-20261206/random-Q8_0.gguf
export FDEC_TEST_Q8_1024=/root/fdec292-bound-roles-20261206/technical-encoder-1024.gguf
export FDEC_TEST_LORA_833_1024=/root/fdec292-bound-roles-20261206/technical-adapter-833-1024.gguf
export FDEC_TEST_LORA_1234_1024=/root/fdec292-bound-roles-20261206/technical-adapter-1234-1024.gguf
export FDEC_TEST_Q5K_1024=/root/fdec307-q5k-20261206-v2/random-q5k-wide.gguf
export FDEC_PRIVATE_SHARED_GUARD_FILE=/root/fdec293-shared-worker-20261206/technical-list.txt
export CARGO_TARGET_DIR="$root/target-qualified-clean"
features=llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
sha256sum --check "$root/source.sha256"
sha256sum --check "$root/fixtures.sha256"
if [[ "$mode" == all ]]; then
    cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib shared_quantized_bound_ -- --ignored --test-threads=1
else
    cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib shared_quantized_bound_profiles_and_current_candidate -- --ignored --test-threads=1
fi
cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib runtime::selected::tests -- --test-threads=1
cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib shared_worker_runs_all_profiles_and_never_issues_legacy_binding -- --ignored --test-threads=1
cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib shared_worker_adaptive_retries_and_restores_across_profiles -- --ignored --test-threads=1
unset FDEC_PRIVATE_SHARED_GUARD_FILE
export CARGO_TARGET_DIR="$root/target-normal"
cargo build --offline --locked --release -p fdemailclassifier-core --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch --lib
sha256sum --check "$root/source.sha256"
sha256sum --check "$root/fixtures.sha256"
