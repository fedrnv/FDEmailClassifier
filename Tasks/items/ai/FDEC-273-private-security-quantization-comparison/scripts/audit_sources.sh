#!/bin/sh
# Reverify immutable source artifacts after the bounded synthetic comparison.
set -eu
umask 077
root=/root/fdec273-security-v2-20261205
cache=/root/fdec265-full-smoke-20261205/cache
cd "$root"
sha256sum -c native-libraries.sha256
sha256sum -c <<CHECKS
8712e96ea778f99e61f9fc0fe115f90c9e262a0addd9a460f9b6fa70d802af71  $cache/8712e96ea778f99e61f9fc0fe115f90c9e262a0addd9a460f9b6fa70d802af71.safetensors
3986d55f8b83e5a56ead33692b2017c59a4e173092d3e4818ec2ec36df6314d8  $cache/3986d55f8b83e5a56ead33692b2017c59a4e173092d3e4818ec2ec36df6314d8.safetensors
f128dfde32c3ae62e720bd08927d2db2cf28b6ebdf672cf6990b2a9072cc46b3  $cache/f128dfde32c3ae62e720bd08927d2db2cf28b6ebdf672cf6990b2a9072cc46b3.json
0abde56d2b09dde97a95724817e0afbdbba84e6851e990c14399f4194764113f  $cache/0abde56d2b09dde97a95724817e0afbdbba84e6851e990c14399f4194764113f.json
16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7  /root/fdec272-release-20261205/source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py
CHECKS
test "$(cat probe.sha256)" = "$(sha256sum native-feature-probe | cut -d ' ' -f 1)"
test "$(cat score.sha256)" = "$(sha256sum target/release/fdec273-private-security-score | cut -d ' ' -f 1)"
test "$(cat corpus.sha256)" = "$(sha256sum corpus.bin | cut -d ' ' -f 1)"
/usr/bin/python3 -B /root/fdec272-release-20261205/source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py --verify-only
printf '%s\n' 'PASS: original encoders, derivatives, specialist artifacts and diagnostic binaries match'
