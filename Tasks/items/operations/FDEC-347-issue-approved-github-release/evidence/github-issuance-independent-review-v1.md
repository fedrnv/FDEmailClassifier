# FDEC-347 independent GitHub issuance review

**Accepted.** The owner-authorized goal coordinator reviewed the manual
GitHub runbook, candidate and credential boundary independently of their
execution. The coordinator independently confirmed release
`493009367`, `draft:false`, publication time `2026-12-22T14:47:47Z`, and
the `v0.1.0.0` ref at exact producer
`93dbbe9d360fa11cb92713390ecc991c2fd5d85b` via
`git ls-remote --refs`. It verified the five unauthenticated release asset
lengths and hashes against the approved inventory. The signed candidate and
the draft-publication controls were independently inspected before issuance.
The production and reconciliation commands were executed by the separate
FDEC-347 task context.

The accepted [public release](https://github.com/fedrnv/FDEmailClassifier/releases/tag/v0.1.0.0) and
[operational receipt](github-issuance-verification-v1.md) cover the GitHub SDK
only. The verified [local candidate result](github-candidate-verification-v1.md)
contains the Linux install/API checks and offline rejection evidence.
