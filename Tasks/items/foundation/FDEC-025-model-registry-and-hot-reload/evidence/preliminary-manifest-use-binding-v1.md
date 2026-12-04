# FDEC-025 preliminary manifest/use binding verification

Published execution base `ce528a4cc0ffb1a87726457f0ee85f26e1d43f90`; developer policy SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`. Windows local environment; synthetic keys, manifests, status and model fixture bytes only.

## Verification

- `cargo test --locked -p fdemailclassifier-core models::selected --lib`: PASS, 16 passed, 3 ignored because they require original private inputs. The selected tests cover exact manifest/description bindings, valid signed documents, different manifest with equal description, invalid signatures and issuer, stale/revoked/incorrect installation status, changed size or component, unchanged registry and budget, both manifest constructors, exact newline bytes and unsupported language abstention.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`, `cargo fmt --all -- --check` and `git diff --check`: PASS. Later changes clarified comments/documentation only and did not change behavior.
- An independent fresh agent reviewed the design and candidate source read-only and identified no blocking defect. It did not execute tests, inspect actual rights, or conduct an independent cryptographic audit. Its documentation finding was corrected.

Canonical LF source SHA-256:

- `crates/core/src/models/selected/manifest.rs`: `c2b474c565ef60c546d96b788a9d8c93573bf0c5b807c98eaeb7131db96dfd23`
- `crates/core/src/models/selected/use_authority.rs`: `6f83c4e33e81a69b168eb6ed8b02b18245c12108b51550dbcb53a41052384b57`
- `crates/core/src/models/selected/tests.rs`: `a7cb69b267c923cbbbc3b9e9b8e1452d99b5ea0b255ff9c6cd6ba0d67597f410`
- `docs/models/local-registry-v1.md`: `ab9d351333e377c3669d9a737248836eb11d4f354ac9a6c63e7fa57847d31ff5`

## Boundaries

The helper checks supplied signatures and binds their manifest and description to the files being prepared. It returns an ordinary candidate and does not activate the registry, create an admitted bundle, authenticate the caller-supplied trust configuration or prove legal rights. The candidate itself does not retain proof of this check, and alternative prepare/activate/rollback paths remain. A future real admission must protect and bind the actual snapshot, trusted issuer/current status, rollback-resistant revision and clock, verify evidence and revalidate before publishing results. Language is caller-supplied and not covered by the current signed documents; a trusted language policy is still required. Unsupported calibration language was observed to abstain.

No trained weights, real email, CUDA, external service, real admission or release was used. Synthetic fixture cleanup is performed by the existing focused test fixtures; previously policy-rejected cleanup targets were not touched.
