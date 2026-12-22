# FDEC-347 GitHub Release preflight

Read-only release preflight on 2026-12-22 used authoritative main
`8b6491c3af2480e2da8f78e5bd45cd7548a37982`, tree
`3d0abe9731ac0a14d84947c82c5e57b9e0f388b5`. FDTasks policy SHA-256 is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`
and the repository rules SHA-256 is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
FDEC-347 remains Planned. `git ls-remote origin refs/heads/main 'refs/tags/*'`
returned the exact main commit and no tags. The unauthenticated GitHub Releases
API returned HTTP 200 with an empty public list. An earlier FDEC-343 restricted
draft and Actions artifact are documented as SDK ZIP staging transport.

| Retained input | Verified identity and scope |
| --- | --- |
| Linux x86_64 Rust SDK source archive | `fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz`, 330,489 bytes, SHA-256 `97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f`. The outer `SHA256SUMS` SHA-256 is `d731c2cdb2360aba14e178c890b02f851af53a49f0c23d46976167ed55a4bbae`. Both local files matched the D008 review. Native compatibility, the actual OSS license and notice audit, inventory and negative cases are reusable at the recorded producer. The D008 GitHub dry-run signature and its fixture-level evidence bindings used synthetic authority. |
| Public FDUpdate Linux x86_64 binary SDK 0.1.0 | `fdemailclassifier-sdk-0.1.0-linux-x86_64.tar.gz`, 14,755,930 bytes, SHA-256 `bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311`. The retained ZIP is 15,608,054 bytes, SHA-256 `e25eb6561022a34e07484edf54cfd660d9cf43e7fa8243a0e35d80c6d648e283`. The retained signed manifest SHA-256 is `07fcb2c48be67786cfe49c202e1060fe4db388222f4f5f61d7ac1271367dfdd9`. It declares `0.1.0`, `x86_64-unknown-linux-gnu`, `fdec-c-abi/1` and `gguf/3`. The tracked FDUpdate approval binds both producer `93dbbe9d360fa11cb92713390ecc991c2fd5d85b` and the separate FDUpdate destination. FDEC-344 already verified public serving and the five binary-package license entries. |

The D007 and D008 independent reviews establish local development acceptance.
The D007 Python distribution advisory block remains applicable. A Git diff
from the accepted FDEC-057 candidate `03fac957e18c6a25af4d00f636ba68a5eb676939`
showed unchanged GitHub dry-run code, release verifier, public distribution
procedure and SDK packager. FDEC-342 grants sequencing authority. The FDEC-343
and FDEC-344 binary approval and credential checks cover FDUpdate. GitHub needs
its own independently approved destination, exact inventory, scoped credential
review and production authorization.

The local GitHub candidate requires `MAJOR.RELEASE.EPIC.ITEM`, tag
`vMAJOR.RELEASE.EPIC.ITEM`, and signed manifest version
`MAJOR.RELEASE.EPIC+item.ITEM`. The development ledger is `0.0.10.2`.
The FDUpdate signature authenticates literal `0.1.0`, so the retained signed
manifest fails the GitHub version identity check for every four-part candidate.
The installed `publish.yml` has `contents: read` and publishes through the
FDUpdate API. `stage-sdk.yml` only retrieves the approved draft asset and
retains the input ZIP. The documented GitHub CLI path requires a preexisting
approved tag and uses `--verify-tag`. This host's PATH has no `gh` command.
The ledger validator separately rejects `release_published` pending a dedicated
verified publisher. That gap concerns recording a verified release transition.

To restart, approve the package set, producer, canonical candidate and tag,
and GitHub transport for independent review. The retained binary and source
archive allow local candidate preparation without a rebuild if their exact bytes
are selected. Prepare the exact plan and checksums, resolve actual artifact
license and notice evidence, and obtain a fresh signed manifest for the selected
GitHub identity. Verify the signed plan and applicable install/API checks
locally. Obtain separate scoped credential and production approval for the
approved tag and issuance path, then verify the public release metadata and
downloaded bytes against the signed inventory. Coordinate the missing ledger
publisher before recording any release transition.

The preflight read retained inputs in place and used public GitHub reads and
Git-object comparison. Existing retained evidence and staging inputs were
preserved. The isolated evidence checkout is disposable after review and
confirmed Git readback.
