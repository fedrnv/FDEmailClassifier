---
schema: fdtasks-spec/v3
id: FDEC-329
title: "Package the Windows dependency notices in the Linux Rust SDK"
type: Bug
area: foundation
component: rust-sdk-source-package
epic_id: FDEC-EPIC-D007
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-047]
created_at: 2026-12-15T13:04:15Z
created_by: codex
atomicity:
  outcomes: ["Restore deterministic Linux Rust SDK source packaging with both checked-in windows-sys 0.61.2 license texts."]
  packets: ["Admit the two exact notice files and verify the source archive, consumer and packaging rejection boundaries."]
  independent_acceptance: false
  boundary_reason: "Both license texts and the archive checks establish one package licensing and integrity outcome."
---

# FDEC-329 Package the Windows dependency notices in the Linux Rust SDK

## Goal and source baseline

At published base `11278cd9f10a9df4034dd147f00d1f1719ad3577`, restore
the ordinary Linux x86_64 Rust SDK source package command on the current
tree. FDEC-047 (closure `d0060318557d0060c63a86a78add051e366b6be2`)
recorded `Unexpected SDK input: docs/api/dependency-notices/windows-sys-0.61.2/license-apache-2.0`
at `e2a5f98bd1e5404fc91a96a17d222493f73c254c`. FDEC-036 added that
Apache-2.0 notice and its distinct MIT sibling `license-mit` in
`fb5ea0bada23ff29067b88aeb9077d87d37713e5`. The current recipe's
case-sensitive `LICENSE*` allowlist excludes both lowercase paths.
See [the checksum recipe and historical receipt](../../../../docs/release/rust-sdk-checksum.md).

## Scope, compatibility and recovery

Limit implementation to `scripts/package/rust-sdk.sh`, a focused local
regression under `scripts/package/` if needed, and the recipe status in
`docs/release/rust-sdk-checksum.md` if needed. Keep both package paths and
exact Git blob bytes. Add only the two exact exceptions and retain the
existing supported-blob check, archive format and metadata, allowlist
behavior for other paths, and no-clobber publication. A failed command
must leave no new output or change existing output. A historical archived
receipt stays valid for its original source. Ownership and closure records
are task-local under FDTasks 5.13.

Risk is medium at the licensing and archive integrity boundary. Verify
locally with a disposable Linux x86_64 Git workspace and scratch outputs,
Rust/Cargo 1.98.0, GNU tar, gzip and GNU coreutils. Reuse trusted locked
Cargo inputs. Runtime model inference, Cargo dependencies and lockfiles,
notice source edits, Windows builds, Python artifacts and licensing or
advisory findings outside this archive defect are outside scope. This
item authorizes local source assembly and verification. Release approval,
signer keys, signing, release workflow dispatch, upload and deployment
require separate operator authority.

## Acceptance matrix

| AC ID | Scenario and local steps | Environment | Expected result |
| --- | --- | --- | --- |
| AC-01 | Run `bash -n scripts/package/rust-sdk.sh`. Run `bash scripts/package/rust-sdk.sh "$candidate" "$scratch/a.tar.gz"` and independently assemble `"$scratch/b.tar.gz"` from the exact current candidate. Use `cmp`, `sha256sum`, and `tar -tzf`. Extract into an empty directory and run `sha256sum --strict -c SHA256SUMS`. For each exact lowercase path compare the extracted file with `git cat-file blob "$candidate:$path"` using `cmp`, and verify one archive member and one checksum entry per path. | Local Linux x86_64, exact candidate commit and two fresh outputs. | Identical archive bytes and digest. Both files have their original names and exact bytes with valid checksums. |
| AC-02 | Recreate the historical reference with `bash scripts/security/verify-rust-sdk.sh 9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08 5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3`. From the fresh current SDK extraction run `cargo +1.98.0 build --locked --offline --target x86_64-unknown-linux-gnu -p fdemailclassifier-example`. | Historical commit and accepted receipt. Fresh current extraction, disposable build output and trusted cached registry inputs. | Historical digest and internal checksums pass. The ordinary extracted Linux Rust SDK consumer builds successfully. |
| AC-03 | In disposable local Git fixtures run the same packager on a malformed commit, on a candidate with a third related unexpected lowercase notice (such as `docs/api/dependency-notices/windows-sys-0.61.2/license-unexpected`), and on a candidate with an exact allowed path replaced by a symlink. Retry against a pre-existing archive path and compare the prior digest. | Private local fixtures and scratch outputs. | Distinct explicit nonzero errors for invalid commit, unexpected path, unsupported input type and occupied output. Failed calls leave no fresh archive and preserve existing archive bytes. |

Record candidate and rule identities, exact commands, tool versions,
archive digest and notice comparisons, outcomes and limitations. Remove
owned disposable fixtures, build outputs and duplicate archives before
closure. FDEC-048 and FDEC-049 retain integrated acceptance and review.
