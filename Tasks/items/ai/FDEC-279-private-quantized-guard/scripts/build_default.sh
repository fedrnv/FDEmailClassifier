#!/bin/sh
# Same private target remains protected; absence of the opt-in must restore defaults.
set -eu
umask 077
ROOT=/root/fdec279-private-v3-20261205
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export PYO3_PYTHON=/root/fdec267-quantization-20261205/venv/bin/python
export CARGO_TARGET_DIR="$ROOT/target"
unset FDEC_PRIVATE_GUARD_FILE
export PATH="$CARGO_HOME/bin:/usr/local/bin:/usr/bin:/bin"
cd "$ROOT/source/bindings/python"
cargo build --offline --locked --release --features native-cpu-avx2 -j2
