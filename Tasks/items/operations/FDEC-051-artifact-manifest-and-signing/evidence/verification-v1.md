# FDEC-051 local verification

Source commit `108654368837ee8d45ae2cbc62d8a2f1ad553edd` and tree `f0084acb43df34b3d1fd1a637b6a9e91cda70d8c`
were published and read back before closure. The verified source follows
resumption `d08b4c987b0b2b0826b6501bc6546e134fc1be3f` and original claim
`6c8b3ddd99482588be7300ee505c5ec550f7e6d5`. The [closure readiness](closure-readiness-v1.json)
binds the exact source, eight file identities, accepted TASK, D008 and its
completed prerequisite, owner, rule files, and dependency inputs. The
owner-pinned model was gpt-6.2-sol. Verification used an enabled Windows
Administrator token, Windows x64 MSVC, PowerShell, Rust 1.98.0
(`88d9e12ae178fab0fb5cc050a94da85685d449ea`), Cargo 1.98.0
(`797e8a9bc`), Node 24.22.1 and npm 11.19.1. Manual FDTasks 5.13 and
native 5.6 retain their separate identities. FDEC-330's rejected submissions
and FDEC-339's approved chronology recovery remain unchanged.

## Acceptance

| Criterion | Local command | Actual result |
| --- | --- | --- |
| AC-01, AC-02 | `cargo test --manifest-path scripts/release/Cargo.toml --locked --offline` | PASS, five CLI contract tests using synthetic keys and assets. Strict verification uses a separately supplied public key and verifies the detached signature over the exact manifest bytes. Exact SDK and model byte lengths and SHA-256 digests, independently expected platform/ABI/model format and the manifest's provenance and license/admission references pass. |
| AC-02 | Same Rust command | PASS. Wrong or missing trusted key, wrong or changed signature, altered manifest bytes, missing or tampered artifacts, byte-length and same-length digest mismatch, incompatible platform/ABI/model format, malformed or oversized JSON, unsafe or duplicate names, symlink assets, missing decision references and existing output reject. The existing signature and original inputs are preserved. |
| AC-01 | `npm.cmd exec --yes --package=ajv-cli@5.0.0 -- ajv validate --spec=draft2020 --strict=false -s schemas/release/artifact-manifest-v1.schema.json -d docs/release/artifact-manifest-v1.example.json` | PASS, the synthetic public schema example validates. The pinned AJV CLI was fetched from the npm registry into managed test scratch. |
| AC-02 | `npm.cmd exec --offline --yes --package=ajv-cli@5.0.0 -- ajv test --spec=draft2020 --strict=false -s schemas/release/artifact-manifest-v1.schema.json -d <managed-temp>/f/*.json --invalid` | PASS, all six independently mutated copies reject. The mutations were name `../sdk.tar.gz`, null license reference, null model admission, schema `fdec-artifact-manifest/v0`, HTTP artifact URL, and version `01.2.3`. |
| Diff and dependency boundary | `cargo fmt --manifest-path scripts/release/Cargo.toml -- --check` and `cargo clippy --manifest-path scripts/release/Cargo.toml --locked --offline --all-targets -- -D warnings` | PASS. The 40 standalone registry entries also matched root `Cargo.lock` on name, version, source and checksum. |
| Source publication scope | `git diff --cached --check` and `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` | PASS, eight source paths in scope and all 221 repository records. |

The signer and verifier use Ed25519 through ed25519-dalek 2.2.0. Artifact
digests use sha2 0.10.9. Only synthetic keys, test fixtures and references
were used. The runtime validates stronger cross-field, filesystem and
authentication constraints beyond the schema shape. This run covers the
Windows offline CLI and public JSON contract. FDEC-052's separate FDUpdate
staging documentation and example now use v2. The single-line reference
update is the only difference from the eight originally retained files.
There was no hosted dispatch, publishing integration, artifact upload,
release, real key use, or independent D008 review.

## Cleanup

The owner removed the exact earlier policy-blocked target. This turn confirmed
its absence and did not retry that deletion. Cargo target, TEMP/TMP, the local
AJV cache and all synthetic fixtures lived under one managed temporary
directory below ignored project `local`. Its absence and the absence of a
new in-worktree Cargo target were confirmed before source publication. The
original Markdown is preserved under ignored
`local/evidence/fdec051/artifact-manifest-v1.md`, SHA-256
`c4d004b59948ea7f8d8672b6ffcd429abbaa20b823040e1d48d56f5532e42c46`,
Git blob `ca4519d0c7b509423bfccc6042e9a57750a012b1`. The other seven
retained blobs and raw file hashes match the published source. Only owned
worktrees are eligible for disposal after verified closure readback.
