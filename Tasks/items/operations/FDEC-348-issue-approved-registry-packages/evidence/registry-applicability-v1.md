# FDEC-348 registry applicability for SDK v0.1.0.0

This assessment speaks to GitHub release 493009367 and Git tag
`v0.1.0.0` at producer `93dbbe9d360fa11cb92713390ecc991c2fd5d85b`. The
authorized binary distribution is the Linux x86_64 C/C++ SDK, version
`0.1.0`. Its signed manifest uses `0.1.0+item.0` and records C ABI v1
and GGUF 3 compatibility. The exact archive is
`fdemailclassifier-sdk-0.1.0-linux-x86_64.tar.gz`, 14,755,930 bytes,
SHA-256 `bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311`.
The GitHub release also carries four accompanying verification files.

The [operator's GitHub authority](../../FDEC-347-issue-approved-github-release/evidence/github-issuance-authority-v1.json)
expressly scopes the effect to the GitHub inventory and excludes registry
packages. The [approved signed plan verification](../../FDEC-347-issue-approved-github-release/evidence/github-candidate-verification-v1.md)
and [issued receipt](../../FDEC-347-issue-approved-github-release/evidence/github-issuance-verification-v1.md)
establish the exact package, notices and install/API checks. The local
plan hash is `8848c85ad5377cd0e5e9a50a7f05be3c7837bff9c1f28f9e976504e67c33bf16`.
The checked plan explicitly sets all three registry targets to null.
The signed inventory contains one artifact of kind SDK. It identifies
the package recipe and license evidence checked in FDEC-347.

## AC-01 Destination applicability

| Destination | Decision for this exact release | Package and approval basis |
| --- | --- | --- |
| crates.io | Inapplicable | No approved source crate or crate coordinates are in the distribution inventory. The tagged Cargo workspace is at development version 0.0.0 and declares `publish = false`. Core, FFI and server inherit that setting. The SDK archive contains compiled libraries and headers, and no signed `.crate` asset. |
| PyPI | Inapplicable | No wheel or PyPI coordinates are in the distribution inventory. The tagged `bindings/python/pyproject.toml` is at development version 0.0.0. The independent D007 review blocks Python distribution on both recorded PyO3 0.23.5 findings. D008 carries forward that disposition. |
| Container registry (GHCR) | Inapplicable | The tagged Dockerfile builds the standalone REST server and copies the server executable into a runtime image. The approved SDK inventory has no OCI archive, manifest digest, platform set or image coordinates. The release plan's documented container route requires those separate approvals. |

Verified the public release by anonymous GET of its exact GitHub release
record and the direct tag identity with
`git ls-remote --refs origin refs/tags/v0.1.0.0`. The five public
names, lengths and digests matched the exact authority record. GitHub's
generated source links do not add a package to the controlled release
inventory. The original signed dry run passed, reported issuance disabled
and matched the exact source, SDK digest, signatures and destination
inventory. Inspected Git blobs at the producer for the Cargo workspace,
member and Python manifests and Dockerfile. The [bound local results](registry-local-check-v1.json)
preserve the anonymous metadata and signed dry-run output.

The independent D008 review R001 covers its frozen local source
`03fac957e18c6a25af4d00f636ba68a5eb676939`. It accepts separate
synthetic registry contracts and defers real issuance to artifact-specific
approvals in D016. The present release has no applicable approved registry
package requiring a receipt. The eventual stable 1.0 requirement in
D010 and D013, D007 Python distribution block, and separate FDUpdate
code/CLI/server and model obligations in FDEC-344 and FDEC-346 retain
their existing scope.

## AC-02 Fail-closed checks

Replayed the real local CLI at the published claim with Node.js 24.22.1
and the FDEC-347 pinned verifier. For each of the three destinations a
disposable candidate copied the accepted SDK and added one synthetic
file with the matching package suffix and a recomputed outer checksum
receipt. The unsigned dry run passed the bounded structure check and
reported issuance disabled. Signed dry run with the actual approved
candidate digest exited 1 with empty stdout and an approved-candidate
digest mismatch. Supplying the changed plan's digest only inside the
local negative fixture also exited 1 with empty stdout because the
complete signed inventory did not match. The original candidate, verifier, SDK, signing companions and checksum
digests matched before and after the checks.

The probes applied only to local candidate copies. No registry namespace
lookups, ownership checks, credentials, production registry mutations,
workflow dispatch, new signature or new package build were required.
Previously published registry coordinates and recovery policy were
preserved. The negative fixture directory was removed. Original
FDEC-347 evidence and the compact audit output were retained.
