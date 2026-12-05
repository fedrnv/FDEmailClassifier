#!/bin/sh
set -eu
umask 077
ROOT=/root/fdec279-private-v3-20261205
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export PYO3_PYTHON=/root/fdec267-quantization-20261205/venv/bin/python
export CARGO_TARGET_DIR="$ROOT/target"
export PATH="$CARGO_HOME/bin:/usr/local/bin:/usr/bin:/bin"
unset FDEC_PRIVATE_GUARD_FILE
/usr/bin/python3 -B "$ROOT/test_cargo_cache.py"
