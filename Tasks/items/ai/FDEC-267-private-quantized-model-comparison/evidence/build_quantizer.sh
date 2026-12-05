#!/bin/sh
# Build only the pinned CPU quantization tool in an isolated task directory.
set -eu
umask 077
root=/root/fdec267-quantization-20261205
source=/root/fdec-linux-build-20261204/llama
expected=29b52d398b294509746ec0a3f28948a3107c0213
test "$(git -C "$source" rev-parse HEAD)" = "$expected"
test -z "$(git -C "$source" status --porcelain --untracked-files=normal)"
test -d "$root"
test ! -e "$root/build"
cmake -S "$source" -B "$root/build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DGGML_NATIVE=OFF -DGGML_CUDA=OFF \
  -DLLAMA_BUILD_COMMON=ON -DLLAMA_BUILD_TOOLS=ON \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_SERVER=OFF
cmake --build "$root/build" --target llama-quantize -j2
test -x "$root/build/bin/llama-quantize"
sha256sum "$root/build/bin/llama-quantize"
