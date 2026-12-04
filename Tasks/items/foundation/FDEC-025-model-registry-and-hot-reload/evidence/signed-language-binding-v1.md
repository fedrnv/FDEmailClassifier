# FDEC-025 signed language binding: software evidence

Published execution base: `b98ffe3255785ff1c3901a390035b378005697d4` (the
exact published revision is also bound in the accompanying execute readiness).
Developer policy SHA-256:
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Only synthetic files, messages, grants, statuses and Ed25519 keys were used.

A separate v2 grant domain and canonical language list now bind a preliminary
candidate's retained language group to the signed grant. The separate opaque
candidate type always rechecks the same v2 grant and its retained language;
v1 remains compatible and cannot be substituted into that type. Grant IDs
share the v1 signed status revocation namespace; issuer-side global uniqueness
across versions is required. This is not runtime admission, issuer setup, a
trusted clock or status service, atomic fencing, or evidence of actual email
language or model quality.

Windows local checks:

- `cargo test --locked -p fdemailclassifier-core models::selected --lib`:
  19 passed, 3 private-input tests deliberately ignored. Tests include v1/v2
  separation, exact language matching, malformed and ambiguous JSON, altered
  signatures, snapshot and grant binding, status update, stale revision,
  revocation, expiry and unchanged registry state. A signed `en` selection
  without an `en` calibration band produces an unsupported abstention.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS.
- `cargo check --frozen --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --features synthetic-fixtures`: PASS for the direct Python consumer.
- A fresh independent agent reviewed version/domain separation, canonical form,
  retained snapshots, status and the final negative-test additions; no blocking
  issue was identified. It did not issue rights, audit cryptography formally or
  conduct real-model inference.

Canonical Git-blob SHA-256 identities:

| File | SHA-256 |
| --- | --- |
| `crates/core/src/models/selected/manifest.rs` | `74199be9c45d82b09fe6490a3c2d0979915603a13d43f4fe2602cc78b8bd15a2` |
| `crates/core/src/models/selected/tests.rs` | `be250d5ebc8e4a34938229387eb126e34dad1341e71326166a14829bd17570b8` |
| `crates/core/src/models/selected/use_authority.rs` | `8edb91488e936858e9d730c4485c8f21c383c969711ccc03c20879f575b2db0b` |
| `crates/core/src/models/selected/use_authority/tests.rs` | `d5d856136bd00e4cfaf9ea87eff8dc04da3fcaf1012b4d61c6c53ae7f341407c` |
| `docs/models/local-registry-v1.md` | `76eac77a3b9382ff0867789268d4e37831c088eae5801792f7e3c9542cffde96` |

Real authority, evidence/rights assessment, supported message-language policy,
trusted issuance and freshness, actual bundle admission and FDFiles activation
remain open. No CUDA, trained model, private message, deployment or release was
used. Prior rejected cleanup targets were left untouched.
