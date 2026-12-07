#!/usr/bin/env bash
# Build two non-distributable, trace-only diagnostic wheels without model inference.
set -euo pipefail
umask 077
root=/root/fdec315-selected-q5-python-20261207
prior=/root/fdec032-quantized-python-20261207
source="$root/diagnostic-source-v1"
work="$root/diagnostic-build-v1"
guard=/root/fdec295-q5-worker-20261206/guard-list.txt
toolchain=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin
python="$prior/packaging-env-v1/bin/python"
[[ ! -e "$work" ]]
cd "$source"
"$python" -I -B "$root/diagnostic_build_check.py" pre >/dev/null
guard_before=$(sha256sum "$guard" | cut -d' ' -f1)
mkdir -m 700 "$work" "$work/target-default" "$work/target-private" "$work/tmp" "$work/wheels-default" "$work/wheels-private"
"$python" -I -B "$root/diagnostic_build_check.py" stage >/dev/null
for mode in default private; do
    extras=()
    if [[ $mode == private ]]; then extras=("FDEC_PRIVATE_SHARED_GUARD_FILE=$guard"); fi
    env -i HOME=/root PATH="$toolchain:/usr/bin:/bin" LC_ALL=C.UTF-8 \
        CARGO_HOME="$work/cargo-$mode" CARGO_TARGET_DIR="$work/target-$mode" \
        RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup \
        FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama \
        CMAKE_BUILD_PARALLEL_LEVEL=2 CARGO_BUILD_JOBS=2 CARGO_NET_OFFLINE=true \
        TMPDIR="$work/tmp" PYTHONDONTWRITEBYTECODE=1 "${extras[@]}" \
        "$prior/packaging-env-v1/bin/maturin" build --offline --locked --release \
        --manifest-path "$source/bindings/python/Cargo.toml" --compatibility off \
        --interpreter "$python" --features native-cpu-shared-lora,native-cpu-avx2,native-cpu-small-ubatch \
        --out "$work/wheels-$mode" >"$work/build-$mode.log" 2>&1
done
[[ $(sha256sum "$guard" | cut -d' ' -f1) == "$guard_before" ]]
"$python" -I -B "$root/diagnostic_build_check.py" post >/dev/null
shopt -s nullglob
default=("$work/wheels-default/"*.whl)
private=("$work/wheels-private/"*.whl)
[[ ${#default[@]} == 1 && ${#private[@]} == 1 ]]
sha256sum "${default[0]}" "${private[0]}" >"$work/wheels.sha256"
printf '%s\n' complete >"$work/completed"
