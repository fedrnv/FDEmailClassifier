# FDEC-329 local verification

## Exact inputs

- Tested source `064c055acdddd91e0f769469433fb13c2167a327`, Git tree `85f8e664094256d935d279cb79dab5b5ae478e30`, exact published claim parent `7b835340a30e175808ebf9d9c7b60f559850ad7e`. The private Linux fixture reconstructed the staged tree from the claim, checked the tree ID and assigned the planned source commit identity. The Windows source commit reproduced the tested SHA and was read back from `origin/main`.
- Immutable task SHA-256 `d29403213581dc41638ef2788789623d65fd5be580106d5c5d056e999952eeba`, FDTasks 5.13 policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and repository rules SHA-256 `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`. The proof binds each applicable rule source and the FDEC-047 dependency closure.
- Local Ubuntu 24.04 WSL2 Linux x86_64 `6.18.58.1-microsoft-standard-WSL2`, Bash `5.2.21(1)-release`, Git `2.43.0`, GNU tar `1.35`, gzip `1.12` and GNU coreutils `9.4`. Pinned Rust `1.98.0 (88d9e12ae 2026-08-18)` and Cargo `1.98.0 (797e8a9bc 2026-08-05)` came from the retained Linux toolchain.

## AC-01 deterministic archive and exact notice bytes

PASS. `bash -n scripts/package/rust-sdk.sh` and `git diff --cached --check` passed. Ran `bash scripts/package/rust-sdk.sh "$candidate" "$scratch/a.tar.gz"` and the same command with `b.tar.gz` as a fresh output. `cmp` confirmed identical bytes and `sha256sum` reported `c13b886b723adc7851ac4b079dc0cd51e98f809b7f8917bd4ff13eecbe9f7246` for both. Inspected `tar -tzf`, extracted `a.tar.gz` into an empty directory and ran `sha256sum --strict --quiet -c SHA256SUMS`. The package metadata identified the exact candidate.

For each path under `docs/api/dependency-notices/windows-sys-0.61.2/`, `git cat-file blob "$candidate:$path"` and `cmp` confirmed the original bytes. Exact member and checksum entry counts were both one for each file.

| File | Git blob | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `license-apache-2.0` | `b5ed4ecec27b39347f6f6c081cf6c512f62bca0a` | 11351 | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `license-mit` | `9e841e7a26e4eb057b24511e7b92d42b257a80e5` | 1141 | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |

## AC-02 historical receipt and offline SDK consumer

PASS. `bash scripts/security/verify-rust-sdk.sh 9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08 5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3` confirmed the historical digest after two recreations and strict internal checksums.

The first consumer preflight stopped before Cargo because the assumed Linux cache `config.json` path was absent. The corrected harness discovered the trusted sparse registry layout, verified 103 cached crate archives against `Cargo.lock`, and used a private Cargo home and target directory. It recreated a current archive with the AC-01 digest, extracted it into an empty directory and checked the internal checksums. Ran `cargo build --locked --offline --target x86_64-unknown-linux-gnu -p fdemailclassifier-example` from that fresh extraction with Cargo and rustc 1.98.0 selected directly by binary path, equivalent to the `+1.98.0` selector. The command returned zero and produced the example executable. The build scope was the ordinary SDK consumer. Cargo emitted three dead-code warnings from core files outside the diff.

## AC-03 rejection and output preservation

PASS. Ran the same recipe against private Git fixtures. The malformed revision `invalid` returned `Use a full Git commit SHA`. A synthetic regular file at `docs/api/dependency-notices/windows-sys-0.61.2/license-unexpected` returned `Unexpected SDK input`. Replacing the exact Apache path with a mode `120000` Git blob targeting `license-mit` returned `Unsupported SDK input type`. All three returned nonzero and each requested new output path remained absent.

Invoked the recipe with the exact current candidate and existing `a.tar.gz`. It returned nonzero with `Output already exists`. SHA-256 before and after matched and `cmp` still matched `b.tar.gz`.

## Admission and cleanup

The first disposable Windows checkout inherited CRLF conversion and the native validator rejected a historical Epic artifact binding. The clean worktree was removed normally and recreated from the same commit with `git -c core.autocrlf=false worktree add --detach`. The native production ledger then passed on the exact LF base and staged claim. Canonical new record hashes and their staged Git blobs were checked.

The initial PowerShell-to-WSL transport reported the trailing carriage return after decoding the script. The completed package, historical and negative checks emitted the expected identities and results. The consumer run used the corrected transport and separate managed scratch.

Both managed Linux scratch directories were checked absent after their exit traps. `cargo clean --offline` removed the consumer build before the successful run exited. The exact source commit was created after scratch cleanup. The clean Windows task worktree is eligible for normal Git worktree removal after published closure readback.
