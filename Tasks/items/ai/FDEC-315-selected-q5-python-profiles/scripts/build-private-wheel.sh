#!/usr/bin/env bash
# Run inside a bounded private CPU unit. This creates no production artifact.
set -euo pipefail
umask 077
root=/root/fdec315-selected-q5-python-20261207
prior=/root/fdec032-quantized-python-20261207
archive="$root/public-source-92c0a29.tar"
source="$root/source"
guard=/root/fdec295-q5-worker-20261206/guard-list.txt
toolchain=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin

[[ $(id -u) == 0 && $(stat -c '%u:%a' "$root") == 0:700 ]]
[[ ! -e "$root/private-build-v1" ]]
[[ $(sha256sum "$archive" | cut -d' ' -f1) == b2878feedfa34cc0ad2e80063f93b6529bee186b92f79c7064c51234a5303206 ]]
tar -df "$archive" -C "$source"
python3 -B "$root/guard_check.py" >/dev/null
guard_before=$(sha256sum "$guard" | cut -d' ' -f1)
mkdir -m 700 "$root/private-build-v1"
work="$root/private-build-v1"
mkdir -m 700 "$work/target" "$work/cargo" "$work/tmp" "$work/wheels"
cp -a "$prior/cargo-wheel-v1/registry" "$work/cargo/registry"

env -i HOME=/root PATH="$toolchain:/usr/bin:/bin" LC_ALL=C.UTF-8 \
    CARGO_HOME="$work/cargo" CARGO_TARGET_DIR="$work/target" \
    RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup \
    FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama \
    FDEC_PRIVATE_SHARED_GUARD_FILE="$guard" CMAKE_BUILD_PARALLEL_LEVEL=2 \
    CARGO_BUILD_JOBS=2 CARGO_NET_OFFLINE=true TMPDIR="$work/tmp" \
    PYTHONDONTWRITEBYTECODE=1 \
    "$prior/packaging-env-v1/bin/maturin" build --offline --locked --release \
    --manifest-path "$source/bindings/python/Cargo.toml" --compatibility off \
    --interpreter "$prior/packaging-env-v1/bin/python" \
    --features native-cpu-shared-lora,native-cpu-avx2,native-cpu-small-ubatch \
    --out "$work/wheels" >"$work/build.log" 2>&1

[[ $(sha256sum "$guard" | cut -d' ' -f1) == "$guard_before" ]]
python3 -B "$root/guard_check.py" >/dev/null
tar -df "$archive" -C "$source"
shopt -s nullglob
wheels=("$work/wheels/"*.whl)
[[ ${#wheels[@]} == 1 ]]
sha256sum "${wheels[0]}" >"$work/wheel.sha256"
printf '%s\n' complete >"$work/completed"
