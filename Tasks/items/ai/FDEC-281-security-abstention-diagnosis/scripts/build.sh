#!/bin/sh
# Rebuild a 24-input low-level diagnostic against the previously verified source.
set -eu
umask 077
root=/root/fdec281-security-20261205
prior=/root/fdec273-security-v2-20261205
test ! -e "$root/source"
test "$(sha256sum "$prior/source.tar" | cut -d ' ' -f 1)" = e0112db0b6ae6c25c9ab9bb345ee7784a39d85c438b52bc28acdfd7656f2dc36
test "$(sha256sum "$prior/native-libraries.sha256" | cut -d ' ' -f 1)" = d9929aee6d573b9d3656479dc5550d2358667b5c857e12fe00c0dfad977d4135
sha256sum -c "$prior/native-libraries.sha256" >/dev/null
cd "$root"
sha256sum -c <<'CHECKS' >/dev/null
32ac053c192e261b0e94b40ba3069b77b09ed9b90d710b3cacb222aafe887130  native_feature_probe.cpp
9cfaede694c019201e6357c37ff404b4d35015ded71c30016ac1a86c9254647a  score/Cargo.toml
0793b0d3e51201712a08fa0c89f78464ecb62b4001077dd28f017fb4b8dad433  score/Cargo.lock
732d4eb6b5369e917d220477032d329e900e96456d119852ed912171f62cee59  score/src/main.rs
CHECKS
mkdir -m 700 "$root/source"
tar -xf "$prior/source.tar" -C "$root/source"
destination="$root/source/Tasks/items/ai/FDEC-281-security-abstention-diagnosis/scripts/score"
mkdir -p "$destination"
cp "$root/score/Cargo.toml" "$root/score/Cargo.lock" "$destination/"
mkdir "$destination/src"
cp "$root/score/src/main.rs" "$destination/src/"
native=/root/fdec272-release-20261205/target/release/build/fdemailclassifier-core-a6fdf7145af672fc/out/fdec-native-build
g++ -O2 -std=c++17 -Wall -Wextra -Werror -Wpedantic "$root/native_feature_probe.cpp" -Wl,--start-group \
  "$native/libfdec_native.a" "$native/llama-source/src/libllama.a" \
  "$native/llama-source/ggml/src/libggml.a" "$native/llama-source/ggml/src/libggml-cpu.a" \
  "$native/llama-source/ggml/src/libggml-base.a" -Wl,--end-group -ldl -lpthread -lm -o "$root/native-feature-probe"
sha256sum "$root/native-feature-probe" | cut -d ' ' -f 1 > "$root/probe.sha256"
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export CARGO_TARGET_DIR="$root/target"
export PATH="$CARGO_HOME/bin:/usr/bin:/bin"
export CARGO_NET_OFFLINE=true
cargo build --offline --locked --release --manifest-path "$destination/Cargo.toml" -j2
sha256sum "$root/target/release/fdec273-private-security-score" | cut -d ' ' -f 1 > "$root/score.sha256"
printf '%s\n' 'Diagnostic probe and scorer built from verified source and libraries.'
