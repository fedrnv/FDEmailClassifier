# Recreate a Rust SDK candidate checksum locally

Use the existing Rust SDK source packager on Linux x86_64 with Git, GNU tar, gzip and GNU coreutils. Start from the recorded candidate commit and use the packager and tool versions from its receipt. Keep the original artifact and receipt read-only. The packager reads the committed files from Git and normalizes archive order, ownership, timestamps and gzip headers.

```bash
bash scripts/security/verify-rust-sdk.sh "$candidate_commit" "$candidate_sha256"
```

Use a full Git commit SHA and the lowercase SHA-256 published in the local candidate receipt. The script creates an ignored `local/` directory in the checkout if needed and uses a private temporary directory there. It builds two fresh archives, compares their bytes and confirms the received digest. It extracts the locally recreated archive and verifies the packaged `SHA256SUMS`. Missing or malformed input, a build or extraction error, or a mismatched digest returns nonzero. The script removes its temporary directory on exit. Keep the confirmed digest with the commit and the versions from `git --version`, `tar --version` and `gzip --version`.

On WSL, use scratch on a filesystem that honors Linux permission modes, such as a project-local ext4 mount. Ordinary DrvFS can record different file modes in the tar archive and change the digest. Mount Linux scratch at the checkout's `local/` for the two-argument command, or pass an existing permission-aware directory inside `local/` as the third argument.

```bash
bash scripts/security/verify-rust-sdk.sh "$candidate_commit" "$candidate_sha256" "$PWD/local/linux-scratch"
```

The supplied directory must physically resolve to `local/` or one of its descendants. The checkout's `local/` cannot be a symbolic link.

The receipt for a new local candidate comes from the existing package command. Run it in an empty scratch location and record the printed digest with the source commit.

```bash
bash scripts/package/rust-sdk.sh "$candidate_commit" "$scratch/candidate.tar.gz"
```

This qualification covers the reproducible Rust SDK source archive. Compiled outputs, Python wheels, optional native source and runtime assets have separate verification requirements. The archive comparison does not exercise buildability or the standalone server. The local Cargo review and artifact-specific release admission still apply. [Locked Cargo supply-chain review](../legal/cargo-supply-chain-review.md).

## Current recipe status

The FDEC-323 receipt for `9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08` provides a positive fixture. Its recorded SHA-256 is `5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3`. At the FDEC-047 review baseline `e2a5f98bd1e5404fc91a96a17d222493f73c254c`, the package recipe stopped on `docs/api/dependency-notices/windows-sys-0.61.2/license-apache-2.0`. The same notice directory has `license-mit`. The package recipe admits both exact lowercase paths. FDEC-329 verifies their original Git blob bytes, archive member names and checksum entries. [FDEC-323 local SDK evidence](../../Tasks/items/foundation/FDEC-323-linux-rust-sdk-source-package/evidence/source-package-verification-v1.md).
