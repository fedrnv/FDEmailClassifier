# FDEC-053 project-local SDK checksum verification

Published verifier source: 6b9f1cac7fa1711d6ca240fe9a4d8e8650a516a1. Git tree: 09a2b3a4b98e319f6a1d64c89e52fbd3c66e3f7b. The verifier
script SHA-256 is b829224bdfb2bdc916a173cf7be0b5b8daba3419d17c5b7f746aef7d96f17d48. Manual readiness and resumption
were published at b29d3d9ebb6f8774002ae13226a0326b0e647521 under FDTasks 5.13 policy
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
and repository rules SHA-256
d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.

## Focused local result

PASS on WSL Ubuntu 24.04 x86_64 with Git 2.43.0, GNU tar 1.35 and
gzip 1.12. All test files and a loop-backed ext4 image were owned by
this isolated checkout under project local. The checkout's local/
was the ext4 mount point in a private mount namespace. The completed
run used a local Git object pack containing the exact producer commit,
its tree metadata, and the exact blobs allowlisted by the packager.
The cache was built and used only inside the private ext4 filesystem.

The retained archive and the unmodified packager were checked against
the [accepted producer receipt](linux-sdk-audit-context-v1.md). Ran the
actual verifier for producer 93dbbe9d360fa11cb92713390ecc991c2fd5d85b
and expected archive SHA-256
97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f:

- PASS bash -n on the verifier.
- PASS bash scripts/security/verify-rust-sdk.sh COMMIT EXPECTED_SHA256
  with default local/.
- PASS with an explicit equal local/ base and with an existing
  descendant whose name contains a space.
- PASS for rejection with exit 1 when using a zero checksum, a checkout
  directory outside local/, a symlink inside local/ resolving outside
  it, a nonexistent scratch base, or an unavailable commit.
- PASS for cleanup after both successful and failing rebuilds. No
  fdec-sdk-check.* work directories survived. The private mount,
  backing image, empty mount point and test scripts were removed. The
  superseded direct-DrvFS object run was stopped after the complete cached
  run passed. Its unmount initially reported busy. Once its process group
  exited, there was no mount or loop attachment and the single owned
  backing file was removed.
- PASS for the tracked root-only Git ignore rule with no checkout-local
  override. Git ignored the local sentinel and listed both scripts as
  tracked. A root sentinel outside local/ and a nested scripts/local/
  sentinel remained outside the rule.
- PASS for the staged Git whitespace check and repository task validator.

The verifier still performs independent archive rebuilds, byte comparison,
outer checksum verification and strict inner SHA256SUMS verification. The
packager and historical recipe were preserved. Scratch on WSL requires
Linux permission semantics for this recipe to reproduce the archive's file
modes. This checkpoint has no independent review verdict.

## Blocker and restart

FDEC-053 remains Blocked pending artifact-specific redistribution review,
production version and signed identity, reviewed publication targets and
credentials, D008 integration and independent review, release acceptance
and explicit operator authorization. FDUpdate provisioning remains a
separate administrator action. No release, live service call, closure or
version request resulted from these checks.
