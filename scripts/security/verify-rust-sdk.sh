#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
export LC_ALL=C GIT_NO_REPLACE_OBJECTS=1
unset CDPATH TAR_OPTIONS GZIP

fail() { printf '%s\n' "$*" >&2; exit 1; }

[[ $# == 2 || $# == 3 ]] || fail 'Usage: bash scripts/security/verify-rust-sdk.sh COMMIT EXPECTED_SHA256 [SCRATCH_BASE]'
[[ $1 =~ ^[0-9a-f]{40}$ ]] || fail 'Use a full Git commit SHA'
[[ $2 =~ ^[0-9a-f]{64}$ ]] || fail 'Use a lowercase SHA-256 digest from the candidate receipt'
revision=$1
expected=$2
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
repo=$(cd -- "$script_dir/../.." && pwd -P)
local_dir=$repo/local
[[ ! -L $local_dir ]] || fail 'Checkout local/ must not be a symbolic link'

if [[ $# == 2 ]]; then
    mkdir -p -m 700 -- "$local_dir"
    scratch_base=$local_dir
else
    scratch_base=$3
fi
[[ -n $scratch_base ]] && cd -P -- "$scratch_base" || fail 'Scratch base must be an existing directory'
scratch_dir=$(pwd -P)
case $scratch_dir in
    "$local_dir"|"$local_dir"/*) ;;
    *) fail 'Scratch base must resolve to checkout local/ or a directory inside it' ;;
esac

# Use the validated working directory for both independent recreations and the
# extracted contents. The relative path also keeps cleanup in that directory.
work=$(mktemp -d -- ./fdec-sdk-check.XXXXXXXX)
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
