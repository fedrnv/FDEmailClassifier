# FDEC-025 preliminary snapshot/use binding verification

Published execution base `8a13dc96277b04ca677c50711b52a75926452549`; developer policy SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`. Windows local environment; synthetic keys, manifests, status and model fixture bytes only.

## Verification

- `cargo test --locked -p fdemailclassifier-core models::selected --lib`: PASS, 17 passed and 3 ignored because they require original private inputs. Coverage includes retained snapshot identity after cache modification; equal description with a different manifest; valid newer status and rejected stale, revoked, tampered, oversized or wrong-installation inputs; different grant or issuer; unchanged registry and released budget.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`, `cargo fmt --all -- --check` and `git diff --check`: PASS.
- An independent agent reviewed the candidate diff read-only. It identified unbounded grant hashing before verification; the verifier now bounds and authenticates documents before grant hashing, and a synthetic oversized-input test was added. The agent rechecked the correction and found no further blocking issue. It did not execute tests, inspect actual rights, or conduct an independent cryptographic audit.

Canonical LF source SHA-256:

- `crates/core/src/models/selected/manifest.rs`: `36b4e2bd4355837515c81f1d696ba2ec35498eee8baf9a2c44e85df7ee9ca48e`
- `crates/core/src/models/selected/use_authority.rs`: `9546818e56ba5911acfb3b4b75d6c04feb9535c94f18a21938a5254f2fa7970d`
- `crates/core/src/models/selected/tests.rs`: `ad07e6598ab66a64d8d48d8eaf33185564be21234e1b0107facf01f51ea22428`
- `docs/models/local-registry-v1.md`: `46c6ad769d53af1312df4271714ce02ade22fc4388d2f09f01eda667a09de65a`

## Boundaries

The opaque preliminary value retains one candidate and binds its manifest, description, installation, issuer and grant identity. A recheck accepts caller-supplied signed status; it does not independently establish a trustworthy issuer, current status pointer, rollback-resistant revision, clock, evidence, legal rights or language policy. It does not activate the registry, create an admitted bundle, or fence later use and publication against revocation. Other preparation and activation paths are unchanged. The caller-supplied language remains unsigned. D003, real admission and FDFiles activation remain separately gated.

No trained weights, real email, CUDA, external service, real admission or release was used. Existing focused synthetic fixtures perform their own cleanup; previously policy-rejected cleanup targets were not touched.
