#!/usr/bin/env bash
set -euo pipefail
umask 077
export LC_ALL=C
unset TAR_OPTIONS XZ_DEFAULTS XZ_OPT

fail() { printf '%s\n' "$*" >&2; exit 1; }

publish_archive() {
    local archive=$1 output=$2 bytes
    bytes=$(stat -c '%s' -- "$archive")
    (( bytes <= 536870912 )) || fail "Archive exceeds FDUpdate artifact size limit"
    ln -T -- "$archive" "$output"
}

# Allow the local size-boundary check to call the same publication guard.
[[ "${BASH_SOURCE[0]}" == "$0" ]] || return 0
[[ $# == 7 ]] || fail "Usage: stock-model-q4.sh STOCK_DIR MODEL_CARD LLAMA_CHECKOUT WINDOWS_PYTHON WINDOWS_SCRATCH NATIVE_BUILD OUTPUT.tar.xz"
[[ "$(uname -sm)" == "Linux x86_64" ]] || fail "Linux x86_64 is required"
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
stock=$(realpath -s -- "$1")
card=$(realpath -s -- "$2")
llama=$(realpath -e -- "$3")
python=$(realpath -e -- "$4")
windows_scratch=$(realpath -e -- "$5")
native=$(realpath -e -- "$6")
output=$(realpath -s -- "$7")
[[ "${output##*/}" == fdemailclassifier-model-linux-x86_64.tar.xz && ! -e "$output" && ! -L "$output" ]] \
    || fail "Output must be a new fdemailclassifier-model-linux-x86_64.tar.xz file"
tar_bin=$(command -v tar)
xz_bin=$(command -v xz)
printf '%s  %s\n' \
    c5040264a2663f3e0fe0963c4518d54e6292f1a84a7279144ac00ed1079d9df5 "$tar_bin" \
    9e38d1c49a0817d6c73e49b912a99baf88b8880da472289b43d3e2adfb2b522e "$xz_bin" \
    | sha256sum --strict -c --status || fail "Unexpected GNU tar or XZ executable"
profile="$repo/training/baseline/qwen-stock-v1.json"
lock="$repo/models/export-model-requirements-win-py314.txt"
[[ "$(git -C "$llama" hash-object --no-filters -- "$profile")" == 11dc7c73fd223c384787eab1f4ef795cced0aae3 ]] || fail "Unexpected stock profile"
[[ "$(sed 's/\r$//' "$lock" | git -C "$llama" hash-object --stdin)" == a0ffc5534ec90cbb79b65f52a908a77d955b5c1f ]] || fail "Unexpected converter wheel lock"

revision=29b52d398b294509746ec0a3f28948a3107c0213
[[ "$(git -C "$llama" rev-parse HEAD)" == "$revision" ]] || fail "Unexpected llama.cpp revision"
[[ -z "$(git -C "$llama" status --porcelain --untracked-files=all)" ]] || fail "llama.cpp checkout is dirty"
(
    cd -- "$llama"
    sha256sum --strict -c <<'CHECKSUMS'
94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d  LICENSE
297502d115010e97b996e20dc9cdcfc90ee293df9b616259e5a646b64f410630  convert_hf_to_gguf.py
CHECKSUMS
)
[[ -f "$card" && ! -L "$card" ]] || fail "Missing exact upstream model card"
[[ "$(git -C "$llama" hash-object --no-filters -- "$card")" == a50b19e76f5274f9ec99f5a5d99873dca5bff25e ]] || fail "Unexpected model card digest"

# Verify at NTFS speed using the existing stock baseline verifier.
"$python" -I -B -c '
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / "training" / "baseline"))
from local_model import verify_snapshot

verify_snapshot(sys.argv[2])
' "$(wslpath -w "$repo")" "$(wslpath -w "$stock")"

quantizer="$native/bin/llama-quantize"
[[ -x "$quantizer" ]] || fail "Missing native CPU quantizer"
printf '%s  %s\n' 74c8333d5e995b20a7d927e6127f25ff0a8fd9d5ae8994dbd3424a0927c81c12 "$quantizer" \
    | sha256sum --strict -c --status || fail "Unexpected CPU quantizer executable"
grep -Fqx "CMAKE_HOME_DIRECTORY:INTERNAL=$llama" "$native/CMakeCache.txt" || fail "Build source mismatch"
grep -Fqx 'GGML_CPU:BOOL=ON' "$native/CMakeCache.txt" || fail "Expected GGML_CPU=ON"
for option in GGML_NATIVE GGML_CUDA GGML_HIP GGML_VULKAN GGML_METAL GGML_SYCL GGML_OPENCL GGML_MUSA GGML_RPC GGML_WEBGPU; do
    grep -Fqx "$option:BOOL=OFF" "$native/CMakeCache.txt" || fail "Expected $option=OFF"
done

work=$(mktemp -d -- "$(dirname -- "$output")/.stock-model.XXXXXXXX")
converter_work=
trap 'rm -rf -- "$work"; if [[ -n "$converter_work" ]]; then rm -rf -- "$converter_work"; fi' EXIT
converter_work=$(mktemp -d -- "$windows_scratch/.stock-conversion.XXXXXXXX")
payload="$work/payload"
mkdir -- "$payload"
mkdir -- "$converter_work/source"
git -C "$llama" archive "$revision" -- convert_hf_to_gguf.py conversion gguf-py \
    | "$tar_bin" -xf - -C "$converter_work/source"
converter="$converter_work/source/convert_hf_to_gguf.py"
model=qwen3-0.6b-stock-q4_k_m.gguf
cat > "$converter_work/metadata.json" <<'JSON'
{
  "general.author": "Qwen",
  "general.description": "Stock Qwen3-0.6B safetensors converted to F16 GGUF and quantized to Q4_K_M.",
  "general.license.name": "Apache-2.0",
  "general.license.link": "https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/LICENSE",
  "general.source.url": "https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca"
}
JSON

# WSL passes Windows paths to the audited Windows Python wheel environment.
# Explicitly set the offline switches inside that process.
"$python" -I -B -c '
from importlib.metadata import version
import os
import runpy
import sys
from pathlib import Path

if sys.platform != "win32" or sys.version_info[:2] != (3, 14):
    raise SystemExit("Expected the audited Windows Python 3.14 environment")
for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    requirement = line.split()[0]
    package, expected = requirement.split("==", 1)
    if version(package) != expected:
        raise SystemExit(f"Unexpected converter dependency version: {package}")
os.environ.update(
    HF_HUB_OFFLINE="1",
    HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
    HF_HUB_DISABLE_TELEMETRY="1",
    TRANSFORMERS_OFFLINE="1",
    OMP_NUM_THREADS="1",
)
os.environ.pop("NO_LOCAL_GGUF", None)
import torch
if torch.version.cuda is not None or torch.version.hip is not None:
    raise SystemExit("Expected the audited CPU-only PyTorch wheel")
sys.argv = sys.argv[2:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
' "$(wslpath -w "$lock")" "$(wslpath -w "$converter")" "$(wslpath -w "$stock")" \
    --outfile "$(wslpath -w "$converter_work/base-f16.gguf")" --outtype f16 --model-name Qwen3-0.6B \
    --metadata "$(wslpath -w "$converter_work/metadata.json")"
"$python" -I -B -c '
import msvcrt
import os
import shutil
import sys

msvcrt.setmode(sys.stdout.fileno(), os.O_BINARY)
with open(sys.argv[1], "rb") as source:
    shutil.copyfileobj(source, sys.stdout.buffer, 4 * 1024 * 1024)
' "$(wslpath -w "$converter_work/base-f16.gguf")" > "$work/base-f16.gguf"
[[ "$(stat -c '%s' "$work/base-f16.gguf")" == "$(stat -c '%s' "$converter_work/base-f16.gguf")" ]] \
    || fail "Transferred F16 byte count mismatch"
"$quantizer" "$work/base-f16.gguf" "$payload/$model" Q4_K_M 4
[[ "$(git -C "$llama" rev-parse HEAD)" == "$revision" && -z "$(git -C "$llama" status --porcelain --untracked-files=all)" ]] \
    || fail "llama.cpp source changed during assembly"

cp -- "$stock/LICENSE" "$payload/LICENSE"
cp -- "$card" "$payload/UPSTREAM-README.md"
cat > "$payload/NOTICE" <<'NOTICE'
Qwen3-0.6B by Qwen. The upstream model is licensed under Apache-2.0.
The upstream LICENSE identifies Copyright 2024 Alibaba Cloud.
Upstream source: https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca
Modification: converted the stock safetensors to F16 GGUF and quantized to Q4_K_M for CPU use.
The package contains no fine-tuning, adapters, training data or llama.cpp binaries.
See LICENSE, UPSTREAM-README.md and PROVENANCE.txt for upstream attribution and source identities.
NOTICE
{
    printf 'model=Qwen/Qwen3-0.6B\nmodel_revision=c1899de289a04d12100db370d81485cdf75e47ca\n'
    printf 'license=Apache-2.0\nconversion=f16\nquantization=Q4_K_M\nquantization_threads=4\n'
    printf 'safetensors_sha256=f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b\n'
    printf 'upstream_model_card_git_blob=a50b19e76f5274f9ec99f5a5d99873dca5bff25e\n'
    printf 'llama_cpp_revision=%s\n' "$revision"
    printf 'stock_profile_sha256=%s\n' "$(sha256sum "$profile" | cut -d' ' -f1)"
    printf 'converter_sha256=%s\n' "$(sha256sum "$converter" | cut -d' ' -f1)"
    printf 'quantizer_sha256=%s\n' "$(sha256sum "$quantizer" | cut -d' ' -f1)"
    printf 'python_wheel_lock_sha256=%s\n' "$(sed 's/\r$//' "$lock" | sha256sum | cut -d' ' -f1)"
    printf 'transport=tar.xz\nxz_threads=4\nxz_preset=0\nxz_block_size=16MiB\nxz_check=crc64\n'
    printf 'tar_sha256=%s\n' "$(sha256sum "$tar_bin" | cut -d' ' -f1)"
    printf 'xz_sha256=%s\n' "$(sha256sum "$xz_bin" | cut -d' ' -f1)"
    printf 'public_redistribution_approved=false\nproduction_admission=false\n'
} > "$payload/PROVENANCE.txt"
(
    cd -- "$payload"
    sha256sum -- LICENSE NOTICE PROVENANCE.txt UPSTREAM-README.md "$model" > SHA256SUMS
    "$tar_bin" --format=gnu --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
        --mode='u=rw,go=r' -cf "$work/package.tar" \
        LICENSE NOTICE PROVENANCE.txt SHA256SUMS UPSTREAM-README.md "$model"
)
"$xz_bin" -T4 -0 --block-size=16MiB --check=crc64 --no-adjust --stdout -- "$work/package.tar" > "$work/package.tar.xz"
publish_archive "$work/package.tar.xz" "$output"
sha256sum -- "$output"
