#!/usr/bin/env bash
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec310-bound-20261206
cd "$root/source"
export PATH=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export CARGO_TARGET_DIR="$root/target-qualified-clean" TMPDIR="$root/tmp"
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export FDEC_PRIVATE_SHARED_GUARD_FILE=/root/fdec293-shared-worker-20261206/technical-list.txt
export CMAKE_BUILD_PARALLEL_LEVEL=2 CARGO_BUILD_JOBS=2 LC_ALL=C.UTF-8
sha256sum --check "$root/source.sha256"
cargo test --offline --locked --release -p fdemailclassifier-core --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures --lib --no-run
sha256sum --check "$root/source.sha256"
