#!/usr/bin/env bash
# Offline verification using random technical fixtures and synthetic signatures.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec312-host-20261207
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
export FDEC_PRIVATE_SHARED_GUARD_FILE=/root/fdec311-worker-recheck-20261206/technical-guard.txt
export CARGO_TARGET_DIR="$root/target-qualified"
features=llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
run_tests() {
    local name=$1
    local expected=$2
    shift 2
    "$@" 2>&1 | tee "$root/test-count-$name.log"
    if ! grep -Fq "test result: ok. $expected passed; 0 failed" "$root/test-count-$name.log"; then
        printf 'Expected %s passing tests for %s\n' "$expected" "$name" >&2
        return 1
    fi
}
sha256sum --check "$root/source.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
run_tests origin 2 cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib host_origin_ -- --test-threads=1
run_tests external 2 cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --test quantized_host_api -- --test-threads=1
run_tests doctest 3 cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --doc quantized_host_v1
run_tests host 6 cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib shared_host_quantized_ -- --ignored --test-threads=1
run_tests legacy 1 cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib shared_quantized_bound_receipt_and_input_are_unique -- --ignored --test-threads=1
run_tests runtime 19 cargo test --offline --locked --release -p fdemailclassifier-core --features "$features" --lib runtime::selected::tests -- --test-threads=1
mkdir -p "$root/consumer/src"
cp Tasks/items/ai/FDEC-312-quantized-host-interface/scripts/host-cdylib.rs "$root/consumer/src/lib.rs"
cat > "$root/consumer/Cargo.toml" <<EOF
[package]
name = "fdec312-consumer"
version = "0.0.0"
edition = "2024"
[lib]
crate-type = ["cdylib"]
[dependencies]
fdemailclassifier-core = { path = "$root/source/crates/core", features = ["llama-cpp-shared-lora", "llama-cpp-avx2", "llama-cpp-small-ubatch"] }
[workspace]
EOF
cp Cargo.lock "$root/consumer/Cargo.lock"
cargo build --offline --release --manifest-path "$root/consumer/Cargo.toml"
python3 -I Tasks/items/ai/FDEC-312-quantized-host-interface/scripts/test-cdylib.py "$root/target-qualified/release/libfdec312_consumer.so"
unset FDEC_PRIVATE_SHARED_GUARD_FILE
export CARGO_TARGET_DIR="$root/target-normal"
cargo build --offline --locked --release -p fdemailclassifier-core --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch --lib
run_tests default-guard 1 cargo test --offline --locked --release -p fdemailclassifier-core --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch --lib host_default_tuple_guard_denies -- --test-threads=1
sha256sum --check "$root/source.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
