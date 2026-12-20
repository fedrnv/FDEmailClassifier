# FDEC-053 exact Linux SDK contents and synthetic signed preflight

The retained archive `fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz`
is 323140 bytes with SHA-256 `65abec809ed4970dd709c9f8719a8da403e48fd758b07ddfbf51f25b9c6fb091`. Producer commit
`7ba446f9413e59d9560e8093b244c29957d00eab` has tree
`5d5e2b6c83ed9a71e1811235705e933f33a22d7b`. This check used the published
manual resumption `f78f5fb7c55e8f3777b0235e4e200af614782efd`,
[readiness](linux-sdk-signed-content-readiness-v1.json), FDTasks 5.13 policy
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`
and repository rules
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

## Exact package inspection

On Windows with Python 3.13.17, read the local archive in place. Enumerated
the producer's packaging allowlist with `git ls-tree -rz` and compared each
payload directly with `git cat-file --batch`. All 206 selected Git blobs
matched. The 320 tar members contain 111 directories and 209 regular files
under one `fdemailclassifier-rust-sdk` root. Every member has a distinct
case-insensitive name, stays under that root and uses the expected uid, gid,
mtime and mode. There are no links, special entries or extra directories.
The three generated files match the recipe's README and build pins and
the reconstructed 208-entry sorted checksum inventory. Read back the
original archive digest after the checks.

The payload contains the SDK's Cargo workspace and lock, core, FFI and server
source, the Rust example, project documentation, license material, the
classification and REST schema and three example response JSON files. The
only two paths below `training/` are `baseline/prompt.py`, used as a build
input by the project, and `calibration/fixtures/boundaries-v1.json`, a
technical fixture. The exact allowlist and payload comparison found no
model weights, private mail, dataset, credential file, compiled library,
registry dependency source, vendored backend or FDTasks snapshot. The
separately fetched llama.cpp backend is pinned in `BUILD-INPUTS.txt` at
`29b52d398b294509746ec0a3f28948a3107c0213` with MIT license SHA-256
`94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d`.
The [native SDK evidence](linux-sdk-native-candidate-v1.md) verified that
exact backend and the retained archive on Ubuntu 24.04 x86_64 with Rust
1.98.0. Its default build, portable CPU linkage, synthetic SDK execution
and Linux FFI ABI v1 smoke define the observed compatibility scope.
GGUF v3 is protocol metadata for the supported model format. Model loading,
production inference, other hosts and downstream distributions require their
own evidence.

| Packed member | SHA-256 |
| --- | --- |
| `LICENSE` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `NOTICE` | `f252cfc36865886b4a700cfc08077351c283dce890a735fee68ecdc58630245c` |
| `README.md` | `25cf5c389afaa57b8dde4e76f1d46f3a3357ff305a4924d7bce0fb324f8c83e6` |
| `BUILD-INPUTS.txt` | `19f50e9625fd334aa7a449031cd214cbb49b5f2626a3f5c05768f923c16ba8cd` |
| `SHA256SUMS` | `23c639d3fde6728591823c10ea50bc5f5642c7d4bc9691cc38d0954c7b9542db` |
| `Cargo.lock` | `75a575071b7a0958244f349204c82fb2ec4d1c35ad3ae200c86c1702a9fb6182` |
| `docs/legal/THIRD_PARTY.md` | `5d734eacfd6d35b9999849722005c7626d8d5c57333ef11b1f421ec5561f5e97` |

## Notices and missing review evidence

All 107 files under `docs/api/dependency-notices/` matched the respective
upstream member byte for byte. Verified each corresponding cached crates.io
archive against the exact lockfile checksum before reading its notice.
The 61 directory groups map to 60 of the 103 SDK lock identities, plus
`target-lexicon 0.12.16` from the separate Python lock. The 43 remaining SDK
lock identities have no mapped notice directory in this tar. Their package
code and binaries are outside the archive. A later vendored or linked
distribution must establish its full set and include applicable notices.

- [D007 independent review R001](../../../../epics/FDEC-EPIC-D007/reviews/R001/RESULT.md)
  accepted development candidate `f8ee8a739a92bf586df0e9a973a545596e199ec0`.
  Its independently rebuilt archive had SHA-256
  `2e28035f8ab370a58d43623f0e1a514909a66b8030dc5f660fdbae57872a2fd9`.
  The two exact lowercase `windows-sys-0.61.2/license-apache-2.0` and
  `license-mit` notices in the current tar match the D007 audit hashes
  `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b`
  and `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383`.
  D007 accepted its own development package and test scope.
- [FDEC-258 closure](../../../governance/FDEC-258-audit-exact-license-exceptions/evidence/license-policy-closure-v1.md)
  and its [BSD and LLVM audit](../../../../../docs/api/dependency-audit-bsd-v1.md)
  cover five exact package identities and seven preserved notices. The
  copies for encoding_rs, subtle, ed25519-dalek, curve25519-dalek and
  target-lexicon match those originals. The audit selects the Apache
  alternative where applicable and retains the required BSD or LLVM terms.
- [FDEC-328](../../../governance/FDEC-328-rest-dependency-admission/evidence/verification-cleanup-blocker-v1.md)
  published its verified implementation at
  `ad0c477fda9ca6a7f83265130771fffad35b1a01` and remains Blocked on
  cleanup and closure. Both matchit 0.8.4 files are present. Its MIT text
  hashes to `de701d0618d694feb1af90f02181a1763d9b0bdeb70a3a592781e529077dba65`
  and its HttpRouter BSD-3-Clause text hashes to
  `162ce11ad71338d0a0c6ebaf5c48af72c6ae237b468859d3656fe2d9ed3f3a85`.
  The four packed Serde notice directories retain the historical
  `serde-1.0.229`, `serde_core-1.0.229`, `serde_derive-1.0.229` and
  `serde_json-1.0.151` names. Both original notice files in each directory
  match the exact current locked 1.0.230 family and serde_json 1.0.157
  archives. Their shared Apache and MIT SHA-256 values are
  `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a`
  and `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3`.
  The [FDEC-328 audit](../../../../../docs/api/dependency-audit-fdec328-v1.md)
  records the mapping and the limited prior advisory assessment.

The packed `docs/api/dependency-audit.md` names an absent
`docs/api/dependency-inventory.json`. The pinned inventory covers only the
initial graph. The archive also omits the FDEC-036 REST audit, the FDEC-328
matchit and Serde audit, and the repository's Cargo supply-chain review
document. Its packed `docs/legal/THIRD_PARTY.md` therefore still describes
a historical empty runtime inventory and requires current audit evidence.
The exact missing producer records are listed below. All admitted notice
copies are present. These gaps concern artifact-local traceability and
completeness of the distribution review. Any actual artifact admission
must resolve and approve its exact current inventory, corroborate the
historic path mappings, and supply the relevant review and notices.

| Absent producer record | SHA-256 in producer commit |
| --- | --- |
| [`docs/api/dependency-audit-fdec036-v1.md`](../../../../../docs/api/dependency-audit-fdec036-v1.md) | `ec0de7db8fa079e86cdaa3bb97997838eb386a53fe822eb7dad29afd2c854ec6` |
| [`docs/api/dependency-audit-fdec328-v1.md`](../../../../../docs/api/dependency-audit-fdec328-v1.md) | `87e2906a0d93d1a1c6cf0b06cd9dc5e3d1dc01ae8311339c56dda677b165ff55` |
| [`docs/api/dependency-inventory.json`](../../../../../docs/api/dependency-inventory.json) | `08a20ca81cc0feebd19ec1b556669172c67c83ab833104809a89016980d7e3d0` |
| [`docs/legal/cargo-supply-chain-review.md`](../../../../../docs/legal/cargo-supply-chain-review.md) | `73d1baceba8350c542826d955f8cbd20f0d2f6caed1144259732dd0b1dd6c297` |

## Synthetic signature and exact-byte rejection

Built the existing FDEC-051 signer and verifier with Rust 1.98.0 using
`cargo build --manifest-path scripts/release/Cargo.toml --locked --offline`
and an ignored temporary target. The release lock SHA-256 was
`d366e41eb7ed8c6bb83636ce1c0db95f2da5a864c34351980226f6b81b8984d2`.
On Node.js 24.22.1, used the existing signer `sign` command and passed its
separate test public key and fresh verifier to
`node scripts/publish/dry-run.cjs --signed-dry-run` with expected
`x86_64-unknown-linux-gnu fdec-c-abi/1 gguf/3`. The dry-run script SHA-256
was `2a0f7035392fee66717a3a88a92b2614b3330f1bab4b2a0cdc28b8691d66f533`.
The synthetic license evidence marker explicitly indicated no operator
license approval. The URL used the published fixture's reserved
`assets.example.org` namespace and a `synthetic-dry-run-only/` path.
The first attempt's `.invalid` URL was rejected by the existing verifier.
The verification did not contact the URL.

The archive-only candidate and detached manifest bound the actual 323140
bytes and their producer source. All registry targets were null. The
existing ledger tuple `0.0.9.7` and signed encoding `0.0.9+item.7`
were test inputs. The result was `offline-signed-dry-run` with
`issuance_enabled: false`. Its draft notice describes free Apache-2.0
project code, commercial use including FDFiles subject to applicable
licenses, third-party terms and separate model and dataset review.

| Synthetic verification identity | SHA-256 |
| --- | --- |
| Candidate JSON | `7ac3cd8be2412110468a0fb40acbb19a427392dbad7614ce6f4922517ee6488e` |
| Outer `SHA256SUMS` | `acb2e0a40ca7d4811d6a64bff9154c50297383bc6aa946abaafe15558ce52931` |
| Build recipe in producer commit | `9959c6ef2bbfa3f0eb11866a07cb0296f9070f5b9c61fe34edeeb6da4edbcd10` |
| Built FDEC-051 executable | `dbe4914faac37757eaf5c9559155ce03bb87c03b73249017d3ccc40a7ab7fd45` |
| Synthetic manifest | `bfc12d95959e64864998295574a6c4049a224d92e86cfc99b95869ddb20b2be5` |
| Synthetic detached signature | `230a7eb66411c88ad5612937c4a79bf087398d1125f99413f1cad0f44709a216` |
| Synthetic public key | `985b8d98be2152978e57bd1a7ec280d405cc9efb9a70ccac0d4cd21e7f1e0b62` |
| Synthetic license evidence marker | `9d2d99c1e909f71a4b9ba8e04013cef28d516c2ab031fe2524540a1b691390c8` |

Flipping one detached-signature byte produced exit 1 and empty stdout.
Separately flipping one archive byte without changing its length and
updating the unsigned checksum receipt also produced exit 1 and empty
stdout. Both attempts reported FDEC-051 verifier rejection. The original
retained archive still matched its initial digest. The ephemeral seed was
removed immediately after signing. The owned temporary build and fixture
directories were removed and checked absent. The positive report above
retains digests only. Archive inspection started with a flat lexical
order assertion, corrected to allow GNU tar's directory traversal order.
Unique names, exact tree membership and the sorted inner checksum inventory remains
independently verified.

## Blocker and restart

This is mechanical evidence for the operator. Artifact-specific review
must resolve the current notice and audit lineage, production version and
signed release identities, exact planned destinations, credential scope,
D008 integration and independent review, release acceptance and explicit
issuance authorization. FDUpdate retains its separate FDEC-052 gates.
The administrator owns the announced FDUpdate provisioning. This
checkpoint has no production approval, release, upload, hosted workflow,
tag, registry effect, FDUpdate mutation, Done event or version request.
