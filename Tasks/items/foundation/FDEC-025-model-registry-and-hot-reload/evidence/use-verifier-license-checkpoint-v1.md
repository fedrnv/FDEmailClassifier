# FDEC-025 synthetic use-verifier checkpoint

Status: implementation candidate preserved privately; not accepted, enabled, or an admission issuer.

A local candidate verifies bounded, canonical synthetic grant and status records using strict Ed25519 signatures. Its caller must independently supply the trust key, expected model and installation identities, trusted status digest, minimum revision and clock. No component is wired to issue a model admission, prove lawful use, or process mail. A separate technical review found no obvious cryptographic bypass but was not an independent cryptographic audit and did not verify real-world rights or trust inputs.

Local validation before checkpoint: five targeted verifier tests passed, including an independent RFC 8032 vector, altered signatures, malformed and oversized input, revocation and time boundaries. `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings` passed. A prior check of the Python bindings with the synthetic feature passed.

`cargo deny check licenses` with cargo-deny 0.22.2 failed: the project allowlist does not include BSD-3-Clause, while it occurs in new `ed25519-dalek 2.2.0` and `curve25519-dalek 4.1.3`, and in already locked `encoding_rs 0.8.44` and `subtle 2.6.1`. The existing lockfile at the published base already contains the latter two; this observation does not establish that the previous complete graph passed or failed. The new dependency must not be accepted before a documented audit and a properly scoped policy correction. Official cargo-deny binary SHA-256: `5a13d3ac867264578357be5faf8f2ec83993bd31394456083500705ca8a49f16`.

The exact candidate is in local Git stash commit `c7d36e9baee046c8eb25cd6a9ca653e68f39b28f`. A backup patch is held outside the repository at `C:/Users/Administrator/AppData/Local/FDEmailClassifier/audit-tools/fdec025-use-verifier-c7d36e9.patch`, SHA-256 `fa7eef6db21664729290318385019df95f4219ff7a8823a71a0a80d41c3044e0`. It contains no real keys, mail, weights, or authority records. Restore only after the license-policy correction is qualified and committed, then revalidate against current published state; never overwrite another owner's work.

Next: qualify a narrowly scoped S001 correction for dependency/license review and allowlist consistency, then resume this existing owner claim and perform all required checks. Actual model admission, trustworthy status distribution and real-mail use remain separate unresolved boundaries.
