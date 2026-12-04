# FDEC-025 synthetic verifier and dependency evidence

Published base: `6ba1d3e9ab3b55d1f07e87039bb2e7355e066e21`. Developer policy SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`. Windows local environment; synthetic keys, records and test messages only. The source candidate was restored from stash `c7d36e9baee046c8eb25cd6a9ca653e68f39b28f`.

## Frozen input identities

- `Cargo.lock`: SHA-256 `f480e183c62688635dc51d21408c31f48d4c1ba878e6afdf777c28050fcb4bfd`
- `bindings/python/Cargo.lock`: SHA-256 `a7da90531ddf2ed2c754d88ee8cd6be93fd369a2fb0db42dc45d712b8c263085`
- `crates/core/Cargo.toml`: SHA-256 `6a70e17a32597e06aab96a56cc6e43734387efcb0cd2fe2b33b06cf6d54e21af`
- `crates/core/src/models/selected.rs`: SHA-256 `bca9dbeed80bf4080ae574e4e045da0925d6e1cb3b9288648960dc0894bddd8e`
- `crates/core/src/models/selected/use_authority.rs`: SHA-256 `df1e74ea39f503b6593c7c6567920d6570ab32cceb86049a7d675dc8020cc4c0`
- `crates/core/src/models/selected/use_authority/tests.rs`: SHA-256 `fd135b0037524bce1eb600402ccc673f02acf433a575a4383090b393dcd1d755`
- `docs/api/dependency-audit-fdec025-v1.md`: SHA-256 `d11626eb8e6c88724fdd153db37f5a17765793621d693028bcd93c60e626bfe9`

## Local verification

- `cargo fmt --all -- --check`: PASS.
- `cargo test --locked -p fdemailclassifier-core models::selected::use_authority --lib`: PASS, 5 tests, 0 failures. Covers an independent RFC 8032 signature vector, canonical form, invalid signatures and keys, scopes, revisions, revocation, sizes and time boundaries.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`: PASS.
- `cargo deny --frozen check licenses` and `cargo deny --frozen --manifest-path bindings/python/Cargo.toml --config deny.toml check licenses`: PASS. The root graph warned that the exact Python-only target-lexicon exception was not encountered.
- `cargo check --frozen --manifest-path bindings/python/Cargo.toml --target-dir target/python --features synthetic-fixtures`: PASS.
- The local delta audit verified lockfile and cached registry archive checksums, license expressions, and all 36 staged notice blobs for 18 newly locked root packages. Python adds a subset of 17. See `docs/api/dependency-audit-fdec025-v1.md` and the separate five-package FDEC-258 audit. Full graph, security and distribution reviews remain open.
- An independent fresh agent reviewed the final working candidate and found no blocking bypass on the scoped verifier boundary. It independently checked both lockfile deltas, exact archives and all root notices: 18 root and 17 Python packages, no mismatches. It did not run behavioral tests or a cryptographic audit, and did not verify real-world rights. Its separate GitHub connectivity check failed; the publishing agent is responsible for current remote reconciliation.
- `git diff --cached --check -- . :!docs/api/dependency-notices`: PASS. License notices intentionally preserve upstream text verbatim, including upstream whitespace.

## Limitations and recovery

The function is not connected to the registry or runtime, does not create an admitted bundle, does not establish a legal basis, and does not handle real mail or model weights. A future caller must obtain and protect the trusted issuer, installation and model identities, status pointer, rollback-resistant revision and clock; review evidence; bind the actual snapshot; and revalidate current status before publishing a result. The preserved candidate stash and backup patch remain as recovery artifacts.

FDEC-258 is Blocked because automatic policy review rejected removal of its two synthetic fixture directories. Its published license-policy changes and exact audit remain available, but its task is not Done. No removal or workaround was attempted in this task. FDEC-025 itself cannot close without its full accepted registry outcome and real authority boundaries.
