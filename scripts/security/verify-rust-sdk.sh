#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
export LC_ALL=C GIT_NO_REPLACE_OBJECTS=1
unset CDPATH TAR_OPTIONS GZIP

fail() { printf '%s\n' "$*" >&2; exit 1; }

[[ $# == 2 ]] || fail 'Usage: bash scripts/security/verify-rust-sdk.sh COMMIT EXPECTED_SHA256'
[[ $1 =~ ^[0-9a-f]{40}$ ]] || fail 'Use a full Git commit SHA'
[[ $2 =~ ^[0-9a-f]{64}$ ]] || fail 'Use a lowercase SHA-256 digest from the candidate receipt'
revision=$1
expected=$2
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)

# Use one private Linux temporary directory for both independent recreations and
# the extracted contents. The existing builder accepts only Git blobs and never
# overwrites a file. This check creates no release output.
work=$(mktemp -d -- /tmp/fdec-sdk-check.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
builder=$script_dir/../package/rust-sdk.sh
bash "$builder" "$revision" "$work/first.tar.gz" >/dev/null
bash "$builder" "$revision" "$work/second.tar.gz" >/dev/null
cmp -s -- "$work/first.tar.gz" "$work/second.tar.gz" || fail 'Recreated SDK archives differ'
actual=$(sha256sum -- "$work/first.tar.gz")
actual=${actual%% *}
[[ $actual == "$expected" ]] || fail "SDK archive SHA-256 mismatch (recreated $actual)"

mkdir -- "$work/unpacked"
tar -xzf "$work/first.tar.gz" -C "$work/unpacked"
(
    cd -- "$work/unpacked/fdemailclassifier-rust-sdk"
    sha256sum --strict --quiet -c SHA256SUMS
)
printf 'Verified Rust SDK source candidate %s SHA-256 %s\n' "$revision" "$actual"
