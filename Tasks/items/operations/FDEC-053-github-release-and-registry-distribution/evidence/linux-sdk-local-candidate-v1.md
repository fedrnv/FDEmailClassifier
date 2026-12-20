# FDEC-053 local Linux x86_64 Rust SDK candidate

The source archive was assembled from published commit 7ba446f9413e59d9560e8093b244c29957d00eab, tree 5d5e2b6c83ed9a71e1811235705e933f33a22d7b.
The owned resumption is 79ed065a9ae223053e827bf524b9a1c06ce0029a. The scope
amendment is 2bbbd574e295ffc37490b59e1a5426695b6cae3f. The FDTasks 5.13 policy
SHA-256 is 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a, and the repository rules SHA-256 is d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.

## Artifact and verification

- Local archive `local/evidence/FDEC-053/sha256/65abec809ed4970dd709c9f8719a8da403e48fd758b07ddfbf51f25b9c6fb091/fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz`.
  It is 323140 bytes with SHA-256 `65abec809ed4970dd709c9f8719a8da403e48fd758b07ddfbf51f25b9c6fb091`.
  The adjacent `SHA256SUMS` receipt is 120 bytes with SHA-256
  `acb2e0a40ca7d4811d6a64bff9154c50297383bc6aa946abaafe15558ce52931`.
  Both were read back from the retained location. The tracked record contains
  the identities and the binary remains in ignored local evidence.
- On WSL Ubuntu 24.04 x86_64, Git 2.43.0, GNU tar 1.35 and gzip 1.12, executed
  `bash scripts/package/rust-sdk.sh COMMIT OUTPUT.tar.gz` independently
  twice for the same published source and distinct paths. The two whole-archive
  digests and `cmp` agreed. The package recipe SHA-256 is `9959c6ef2bbfa3f0eb11866a07cb0296f9070f5b9c61fe34edeeb6da4edbcd10`.
  The published verifier SHA-256 is `ca5537058df74a85724dce9722e3a29f1a65e284af5e0abb74f61b5b7ab875dd`. Its double assembly,
  exact comparison, extraction and strict checksum operations ran under the
  project-local scratch path because the verifier itself uses a fixed /tmp path.
- After `tar -xzf`, `sha256sum --strict --quiet -c SHA256SUMS` passed.
  The manifest covers every one of the 208 payload files. The archive has
  209 regular files including the manifest. The internal `BUILD-INPUTS.txt`
  SHA-256 is `19f50e9625fd334aa7a449031cd214cbb49b5f2626a3f5c05768f923c16ba8cd`.
  The internal `SHA256SUMS` SHA-256 is
  `23c639d3fde6728591823c10ea50bc5f5642c7d4bc9691cc38d0954c7b9542db`.
- Verified that every admitted tracked payload matched its Git blob and all
  literal Rust compile-time includes resolved within the package. The package
  includes the exact tracked OpenAPI document, license and third-party notice
  materials, and only the admitted prompt source and synthetic calibration
  data from training paths. There are no model bytes, raw email, private
  training material, credentials or compiled binaries in the archive.
- Windows-host Cargo 1.98.0 ran `cargo +1.98.0 check --manifest-path Cargo.toml
  --offline --locked --workspace --target x86_64-unknown-linux-gnu`
  from a fresh extraction of the exact archive with an empty target directory,
  using copies of 103 lockfile-verified registry archives under project-local
  scratch. All four members passed, including the server. Core emitted three
  existing dead-code warnings. This was a cross-target check with default
  features. A native Linux compile, link, runtime test and native llama.cpp
  build were unavailable in this run because the WSL environment had no Cargo
  toolchain.
- With Node.js 24.22.1, the existing `node scripts/publish/dry-run.cjs
  --dry-run CANDIDATE ASSET_DIR` accepted the exact archive-only plan with
  `issuance_enabled: false`. The candidate JSON SHA-256 is
  `7ac3cd8be2412110468a0fb40acbb19a427392dbad7614ce6f4922517ee6488e`.
  The CLI SHA-256 is `2a0f7035392fee66717a3a88a92b2614b3330f1bab4b2a0cdc28b8691d66f533`. The plan used ledger tuple 0.0.9.7 (sequence 179)
  strictly as offline metadata. An altered receipt was rejected with empty
  stdout and an asset checksum mismatch. The receipt was restored, and the
  archive digest remained exact. An occupied recipe output path was rejected
  without changing the existing archive.
- `git diff --cached --check` and `scripts/validate_tasks/repository.ps1`
  passed for the exact staged one-line scope correction (223 records).

## Comparison and cleanup

The first preceding recipe archive from
8dfc3f5b218de92646932e8a54b36b442bea1741 had SHA-256
`37b7b1e7fec18cc9bf9df742c479eda5837a5481248e86b0b524d29b0d0337a4`.
Its tar contained the server's unconditional OpenAPI include and omitted the
referenced file. Its default DrvFS headers used mode 0777. Staging the single
allowlist correction while that predecessor's secondary replay was running
interrupted the earlier Bash process with an EOF error. The first archive
and its tar listing establish the omission. The predecessor replay supplies
no reproducibility result. The corrected archive used a temporary
metadata-enabled DrvFS mount confined to the owned project scratch and
contains ordinary mode 0755 directories and 0644 files with normalized epochs
and ownership.

A precheck unmount reported busy while the final wrapper held its working
directory. After the wrapper completed, a read-only mount inventory confirmed
neither scoped mount remained active. Tool policy rejected deletion of the
owned scratch before executing the combined verification and removal command.
No deletion retry occurred. The exact residual directory is
`local/fdec053-sdk-ae73d47f1b313f64c0dc181f2d214dbc`. The disposable, separate Git worktree
`local/worktrees/fdec053-sdk-current` is eligible for ordinary removal after
exact remote readback of this checkpoint.

## Blocker and restart

The local candidate satisfies the archive preparation portion of FDEC-053.
The published version authority, production manifest and exact signed assets,
artifact-specific compatibility and license decisions, reviewed target and
credential readiness, D008 integration and independent review, release
acceptance, and explicit operator authority for exact applicable hosted and
issuance effects remain pending. The separate FDEC-052 route retains its own
live gates. No model publication, release, tag, registry, credential, hosted
or FDUpdate effect was exercised. This checkpoint carries no Done event or
version request.
