#!/bin/sh
# Build the optional CPU feature against the exact previously tested source.
set -eu
umask 077
ROOT=/root/fdec278-cpu-20261205
SOURCE=/root/fdec276-profile-20261205/source
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export PYO3_PYTHON=/root/fdec267-quantization-20261205/venv/bin/python
export CARGO_TARGET_DIR="$ROOT/target"
export PATH="$CARGO_HOME/bin:/usr/local/bin:/usr/bin:/bin"
cd "$SOURCE/bindings/python"
cargo build --offline --locked --release --features native-cpu-avx2 -j2
