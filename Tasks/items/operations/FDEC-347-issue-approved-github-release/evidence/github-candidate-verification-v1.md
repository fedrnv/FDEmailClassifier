# FDEC-347 signed GitHub candidate verification

Local candidate preparation and verification passed on 2026-12-22 under the
exclusive published claim `326a285bbd89ec54c5ba613de7f0d1d66efef647`. The approved candidate is `0.1.0.0`
with prospective tag `v0.1.0.0` and signed manifest version `0.1.0+item.0`.
The binary producer is `93dbbe9d360fa11cb92713390ecc991c2fd5d85b`.
The policy SHA-256 is `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and the repository rules SHA-256 is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`. The [operator decision](github-candidate-authority-v1.json) and
[claim readiness](github-candidate-readiness-v1.json) bind the approved local work.

The retained local package is under
`local/evidence/FDEC-347/github-v0.1.0.0/`. Its exact inventory and receipts follow.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `candidate.json` | 372 | `8848c85ad5377cd0e5e9a50a7f05be3c7837bff9c1f28f9e976504e67c33bf16` |
| `artifact-manifest.json` | 814 | `89cd86f24006ed790827ccb88c1dc897aa815682a20f6b5c595b7158bc554e42` |
| `artifact-manifest.sig` | 64 | `549b2af213ff54a24d4996a44519f2b8c1b8337d394edc727b9089dd0a0a7e18` |
| `public-key.bin` | 32 | `ce056e521afad01f209a7e60fadb891ee41182b3499bae57430449d304411c86` |
| `assets/SHA256SUMS` | 114 | `14463ff48cc9f21d36a5289ea420a1cd87460af4c0c0a020923e3965cad6d434` |
| `assets/fdemailclassifier-sdk-0.1.0-linux-x86_64.tar.gz` | 14,755,930 | `bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311` |
| `reports/archive-inspection.json` | 1,144 | `57d0d0b3dc064e6092797780b167edd92c2d66b5be8c0e1ca51e333fbbe7fe8a` |
| `reports/unsigned-dry-run.json` | 1,152 | `72051b43cd0f3beba63783c67add85a3209a9e503cfe8679595264311fb3d681` |
| `reports/signed-dry-run.json` | 1,980 | `5da3314a0f12816ef638b15bd50d3ef866f6937e4107c44e9c40cc3c51688ba9` |
| `reports/negative-checks.json` | 253 | `e6b49de351b1ad4cf77511d8620fcc33476b7f357a572b25ff5da8f4d322cc3c` |
| `reports/linux-install-api.txt` | 269 | `0ba9771ba81ef1c6a197a27ea981b8b9ba3ddaefae43c0960d5d8460c2f13c27` |

The source archive, registry packages, datasets and model weights are outside
this one-archive candidate. The signed `gguf/3` field describes SDK
compatibility. The signed recipe digest
`fc6cd9bd5b4c0bbb65007bd8ee75ea8ab64f138883e8a710038db21f38437796`
and license evidence digest
`b355864f903507e1fcce343a00dbf85b282d9b321e38d0c7ec425215ed02eebe`
match the actual FDEC-343 records. The package audit verified all 245
confined regular entries, 244 complete inner checksums, two headers against
the producer, and all five license and notice digests. The public notice
states that the Apache-2.0 code is free of charge and commercial use is
permitted under applicable license terms. Third-party notices ship in the archive.

The pinned Windows `fdec-release-manifest.exe` SHA-256 is
`1eaca0ae9dd58b154abc2026d3a10769b6584ba44ec7838585a7fc31b0206aca`.
The committed locked verifier sources and toolchain inputs match their recorded
build source `7238e151ea02d202c99c3e521fee09f41840de9a`. A synthetic
canonical sign/verify roundtrip proved the current-user-only scratch ACL and
Windows DeleteOnClose input before the approved SDK key was opened using
CurrentUser DPAPI. The canonical signer produced the signature and the strict
verifier accepted it under the approved public fingerprint. Temporary seed
file absence and array clearing were checked. The signing scratch was removed.

On Windows, `node scripts/publish/dry-run.cjs --dry-run` and
`--signed-dry-run` both passed for the exact local inputs and reported
`issuance_enabled: false`. The independent coordinator repeated the
canonical signed dry run. A wrong outer receipt and a changed signature copy
each failed closed with empty stdout. The original candidate and archive
digests still matched. On WSL Ubuntu 24.04 x86_64, the extracted package passed
strict checksum replay and architecture and loaded-library checks. The C11
consumer passed against the shipped shared and static libraries, and the
C++17 example and model-free linked consumer passed against the shipped
headers and shared library. Owned install, signing and negative fixtures were
removed. The retained original SDK and signed candidate are preserved.

GitHub public readback on the claim returned no tag refs and HTTP 200 with an
empty release list. AC-01 remains open for publication and exact public receipt
verification. Before issuance, independently approve the finalized release,
scoped credentials and selected GitHub issuance path, and obtain explicit
production authority for the exact tag and asset set. Then verify the tag
resolves to the approved producer and compare the public metadata and downloaded
asset bytes with the checked candidate. A release ledger transition requires
its separately verified publisher.
