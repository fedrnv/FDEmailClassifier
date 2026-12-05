#!/bin/sh
# Build pinned CPU-only diagnostic tools in a separate task directory.
set -eu
umask 077
root=/root/fdec267-quantization-20261205
source=/root/fdec-linux-build-20261204/llama
test ! -e "$root/build-inference"
/usr/bin/python3 -B "$root/verify_llama_source.py"
env -i PATH=/usr/bin:/bin LC_ALL=C GIT_NO_REPLACE_OBJECTS=1 \
  GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 \
  cmake -S "$source" -B "$root/build-inference" -DCMAKE_BUILD_TYPE=Release \
  -DGGML_NATIVE=OFF -DGGML_CUDA=OFF \
  -DLLAMA_BUILD_COMMON=ON -DLLAMA_BUILD_TOOLS=ON \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=ON -DLLAMA_BUILD_SERVER=OFF
env -i PATH=/usr/bin:/bin LC_ALL=C GIT_NO_REPLACE_OBJECTS=1 \
  GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 \
  cmake --build "$root/build-inference" --target llama-completion llama-embedding -j2
/usr/bin/python3 -B "$root/verify_llama_source.py"
test -x "$root/build-inference/bin/llama-completion"
test -x "$root/build-inference/bin/llama-embedding"
sha256sum "$root/build-inference/bin/llama-completion" "$root/build-inference/bin/llama-embedding"
