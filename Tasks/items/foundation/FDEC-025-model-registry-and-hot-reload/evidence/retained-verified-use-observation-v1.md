# Retained candidate preliminary v2 use observation

Published execution base `3aee423cebfdedddfaf0167eb26af14cffb0750a`;
developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Windows local CPU, Rust/Cargo 1.98, synthetic files, keys and records only.
Native 5.6 execute admission passed with the accompanying accepted readiness.

The retained language-bound candidate can now return an opaque observation
after rechecking the same signed v2 grant and current caller-supplied status.
Grant ID, evidence and document digests, validity windows and status revision
come from the same strict verification pass. Candidate, installation, issuer,
manifest, description and language remain bound to the held snapshot. The
observation borrows the candidate; the existing `recheck` API still returns
its original `Result<(), RegistryError>`.

## Verification

- `cargo test --locked -p fdemailclassifier-core models::selected --lib`:
  PASS, 22 passed, 3 ignored because they need original private inputs.
  This includes language-bound candidates, signature/domain checks, revocation,
  status and grant windows, retained identity and a different signed grant.
- After strengthening the changed-grant-ID case, the affected
  `models::selected::tests::language_bound_candidate_rechecks_held_snapshot_and_never_accepts_v1`
  test was rerun: PASS. It proves grant B and a status revoking A are independently
  valid, then the original candidate rejects B with `IntegrityMismatch`.
- `cargo test --locked -p fdemailclassifier-core --doc`: PASS, one compile
  and six compile-fail tests. External `rustc` probes confirmed error E0451 for
  private fields and E0515 for trying to outlive the candidate, rather than an
  unrelated missing import or toolchain failure.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check`, `git diff --check`, and `cargo check --locked
  --manifest-path bindings/python/Cargo.toml --target-dir target/python`: PASS.
  Clippy was repeated after the affected test was strengthened.
- A separate agent reviewed the candidate without executing tests, requested
  the independently valid changed-grant control, and reviewed the correction
  without further blocking findings.

Git blob identities: `manifest.rs` `2cf0c8d071b47d8c584da494fe4e1867508dd5dd`;
`use_authority.rs` `ee1439f3ab5be7647f16435b6e9b9bcbf7d73a58`;
`tests.rs` `de68d838dc00ccd025f6cb78f402c38d999108af`;
`docs/models/local-registry-v1.md` `9a19ba491e632adc0a73775f5e288b8171266636`.

The observation is not model admission, proof of issuer authority, current
status, trusted time, rights, message language or a publication fence. Inputs
must be independently trusted and rechecked at the actual use and result
boundaries; a returned observation can immediately become stale. FDFiles
`model_identity` still needs an exact versioned mapping to this candidate before
real publication. No trained weights, real mail, CUDA, activation or release
was used. FDEC-025 closure, D003, real-model qualification and FDS-2006/2008
remain open. Previously rejected cleanup targets were not touched.
