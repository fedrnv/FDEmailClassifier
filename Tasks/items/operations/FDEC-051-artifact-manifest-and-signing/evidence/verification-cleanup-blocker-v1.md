# FDEC-051 local verification and cleanup blocker

The exact staged candidate tree dceade9d08c7f09f6a45408db3f20823c306209c
was tested on published exclusive claim 6c8b3ddd99482588be7300ee505c5ec550f7e6d5.
The source stays staged in C:/GitHub/FDEmailClassifier/local/worktrees/fdec051-manifest.
The claim binds the accepted TASK, FDTasks 5.13 policy
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a,
repository rules, and pinned upstream 5.6 identity under separate native
qualification. Verification used Windows x64 with an enabled Administrator
token, PowerShell, gpt-6.2-sol, Rust 1.98.0 (88d9e12ae) and Cargo 1.98.0
(797e8a9bc). The source candidate is local and pending the cleanup disposition.

## Technical verification

| Criterion | Command | Result |
| --- | --- | --- |
| AC-01 and AC-02 | cargo test --manifest-path scripts/release/Cargo.toml --locked --offline | PASS, 5 CLI cases. The synthetic SDK and model assets verified against the versioned manifest, expected platform and compatibility, and exact detached signature under a separately supplied public key. Cases rejected altered or missing inputs, wrong keys, an altered signature, unsafe/duplicate filenames, symlink assets, missing license/admission references, malformed and oversized JSON, wrong compatibility, and same-length SHA-256 or length mismatches. An existing output was preserved and per-fixture scratch was removed. |
| AC-01 and AC-02 | npm.cmd exec --yes --package=ajv-cli@5.0.0 -- ajv validate --spec=draft2020 --strict=false -s schemas/release/artifact-manifest-v1.schema.json -d docs/release/artifact-manifest-v1.example.json | PASS for the synthetic positive example. The first offline invocation found no cached AJV package. The repository-pinned test-only AJV was fetched into the owned target/npm-cache and the positive check completed. |
| AC-02 | npm.cmd exec --offline --yes --package=ajv-cli@5.0.0 -- ajv test --spec=draft2020 --strict=false -s schemas/release/artifact-manifest-v1.schema.json -d scripts/release/target/schema-fixtures/*.json --invalid | PASS, six synthetic negative fixtures for unsafe name, null license reference, null model admission, wrong schema, non-HTTPS URL, and invalid version. |
| AC-01 and AC-02 | cargo fmt --manifest-path scripts/release/Cargo.toml -- --check; cargo clippy --manifest-path scripts/release/Cargo.toml --locked --offline --all-targets -- -D warnings | PASS. Each of the 40 registry entries in the standalone lock matches an existing root lock entry by name, version, source and checksum. |
| Candidate scope | git diff --cached --check; source path and index review; powershell -NoProfile -File scripts/validate_tasks/repository.ps1 | PASS, eight source paths under the accepted scope and all 220 repository records. |

The signer and verifier use ed25519-dalek 2.2.0 and SHA-256 uses sha2 0.10.9.
The verification uses synthetic keys and assets. It covers the offline contract
on Windows. FDUpdate approval metadata and publishing integration are
separate. No hosted dispatch, upload, release, weight redistribution or
production signing took place. An independent D008 review is still required.

## Cleanup blocker and restart

The host's automatic command policy rejected the native PowerShell recursive
disposal of exactly
C:/GitHub/FDEmailClassifier/local/worktrees/fdec051-manifest/scripts/release/target
before execution with “blocked by policy”. There was no deletion or retry.
Read-only inspection confirmed this is a directory holding 1784 files
(218156701 bytes), including transient Rust outputs, the AJV tool cache,
and six synthetic negative schema fixtures. Preserve this exact directory,
its containing worktree, and the staged source. Other retained paths and
worktrees are outside this task.

The authorized owner must dispose of the exact directory or supply a
recorded cleanup disposition admissible under FDTasks 5.13. On continuation,
verify the disposition read-only, refresh authoritative main, reconcile the
Codex ownership and recorded Blocked status and publish the authorized
exact-base resumption. Verify the eight staged worktree and index identities
below and revalidate the task, governing rule bytes and inputs. Changed
functional inputs require their affected checks. Publish the exact verified
source, verified closure and unique first version request only after the
cleanup condition is satisfied.

## Source file identities

- docs/release/artifact-manifest-v1.example.json | Git blob 095ed442fac16e5ab911b9b44417e680b941086b | SHA-256 b34d436e14d5e5d30ee1867572521f382c5b295228beb775bca37dab13e08644
- docs/release/artifact-manifest-v1.md | Git blob ca4519d0c7b509423bfccc6042e9a57750a012b1 | SHA-256 c4d004b59948ea7f8d8672b6ffcd429abbaa20b823040e1d48d56f5532e42c46
- schemas/release/artifact-manifest-v1.schema.json | Git blob 818ee4fd5a885e745d94402b81a1274b072c088e | SHA-256 b29dd225b569394a302fe4b5b5f5c11b19daeb267542f97fcf69a5616cc41d48
- scripts/release/Cargo.lock | Git blob 946ec895b987e49c35a88fbd055e514c7367d1ce | SHA-256 d366e41eb7ed8c6bb83636ce1c0db95f2da5a864c34351980226f6b81b8984d2
- scripts/release/Cargo.toml | Git blob b7df8cfeee403c9eae2355b956b085403005cd98 | SHA-256 a90bfe70092a13fea07675102f67c54b7af2795830b34e0676ae91a7cd204ffc
- scripts/release/src/main.rs | Git blob 400a63a7b3d39d67d6a090803beff44fd4b2012a | SHA-256 c303c708f386e53fc286314fd7aed55372c1640f7abbac51057c4ad3a11bcb68
- scripts/release/src/manifest.rs | Git blob 3dd82d297419445e3f4f010b03e01696ef5c2460 | SHA-256 5a2cca68039e09178998a1f62c83767b12f9cf45fe24453fbfdc80c25822a879
- scripts/release/tests/contract.rs | Git blob 60b9ff7c8740b632f134a310e18934a03d1086be | SHA-256 eda037f4cacd7e9049ae18fce34e3a6f01b040e97402c9a5a576be67ec4d19e2
