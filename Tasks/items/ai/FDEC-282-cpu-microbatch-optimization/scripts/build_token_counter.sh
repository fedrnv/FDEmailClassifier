#!/bin/sh
# Build a private token-count-only diagnostic against the verified native build.
set -eu
umask 077
root=/root/fdec282-microbatch-20261205
test ! -e "$root/token-counter-v3"
test "$(sha256sum "$root/token_counter.cpp" | cut -d ' ' -f 1)" = 2554b16a9c22ca57ec125044af99abdac8de5195a2ed08def8f778963161547e
native=/root/fdec282-microbatch-20261205/target-private/release/build/fdemailclassifier-core-3371d6d6c06af45a/out/fdec-native-build
test -f "$native/libfdec_native.a"
g++ -O2 -std=c++17 -Wall -Wextra -Werror -Wno-error=deprecated-declarations -Wpedantic -DFDEC_SMALL_CPU_UBATCH=1 -DGGML_USE_CPU \
  -I/root/fdec-linux-build-20261204/llama/include -I/root/fdec-linux-build-20261204/llama/ggml/include \
  "$root/token_counter.cpp" -Wl,--start-group "$native/llama-source/src/libllama.a" \
  "$native/llama-source/ggml/src/libggml.a" "$native/llama-source/ggml/src/libggml-cpu.a" \
  "$native/llama-source/ggml/src/libggml-base.a" -Wl,--end-group -ldl -lpthread -lm -o "$root/token-counter-v3"
sha256sum "$root/token-counter-v3" | cut -d ' ' -f 1 > "$root/token-counter-v3.sha256"
printf '%s\n' 'Private token counter built.'
