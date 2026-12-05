#!/bin/sh
# Rebuild the corrected, non-disclosing scorer in a separate candidate tree.
set -eu
umask 077
root=/root/fdec281-security-20261205
prior=/root/fdec273-security-v2-20261205
test ! -e "$root/source-v2"
test "$(sha256sum "$prior/source.tar" | cut -d ' ' -f 1)" = e0112db0b6ae6c25c9ab9bb345ee7784a39d85c438b52bc28acdfd7656f2dc36
cd "$root"
sha256sum -c <<'CHECKS' >/dev/null
9cfaede694c019201e6357c37ff404b4d35015ded71c30016ac1a86c9254647a  score-v2/Cargo.toml
0793b0d3e51201712a08fa0c89f78464ecb62b4001077dd28f017fb4b8dad433  score-v2/Cargo.lock
c5e87b3e8a432a19ee0ac06282d959a878e426391f479aba3eff92b749aee344  score-v2/src/main.rs
CHECKS
mkdir -m 700 "$root/source-v2"
tar -xf "$prior/source.tar" -C "$root/source-v2"
destination="$root/source-v2/Tasks/items/ai/FDEC-281-security-abstention-diagnosis/scripts/score"
mkdir -p "$destination/src"
cp "$root/score-v2/Cargo.toml" "$root/score-v2/Cargo.lock" "$destination/"
cp "$root/score-v2/src/main.rs" "$destination/src/"
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export CARGO_TARGET_DIR="$root/target-v2"
export PATH="$CARGO_HOME/bin:/usr/bin:/bin"
export CARGO_NET_OFFLINE=true
cargo build --offline --locked --release --manifest-path "$destination/Cargo.toml" -j2
sha256sum "$root/target-v2/release/fdec273-private-security-score" | cut -d ' ' -f 1 > "$root/score-v2.sha256"
printf '%s\n' 'Corrected private scorer built from verified source.'
