# Authenticated status and in-process observation

Published execution base `239877151303c75b4b762b8088ffc4132cd6c25c`;
developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Windows local CPU, Rust `1.98.0`, Cargo `1.98.0`, synthetic keys and records.
Native 5.6 execute admission passed with the accompanying accepted readiness.

Status authentication is separate from checking a grant and accepts a validly
signed revocation or a future/expired status without claiming it is current.
The existing v1/v2 use verifier shares that authentication and independently
checks current digest, revision floor, times, lifetime, scope and revocation.
An in-process observer is bound to the issuer and installation, rejects lower
revisions and holds a same-revision conflict until a newer signed status.

## Verification

- `cargo test --locked -p fdemailclassifier-core models::selected --lib`:
  PASS, 22 passed, 3 ignored because they require original private inputs.
  Includes v1/v2 compatibility, trusted digest and time boundaries, independent
  observation of signed revocation, expired and future statuses, malformed
  inputs, wrong issuer and installation, replay and same-revision conflict.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check`, and `git diff --check`: PASS. An earlier test
  run passed before the reviewer-requested additional assertions; the final
  focused test above ran after both assertions were added.
- A separate agent reviewed the candidate without executing tests. It found
  that the first time test also revoked the grant and that observer installation
  mismatch lacked direct coverage. Both tests were corrected and the agent
  reviewed the corrected diff without further blocking findings. Multiple
  simultaneous invalid inputs can now return a different first error class;
  both old and new orders reject them, and no priority contract is claimed.

Git blob identities: `use_authority.rs`
`0297c056b8c541b324aefe3217ea77f97c597534`; `use_authority/tests.rs`
`9250090e608d48ae7f1a98775be2972c471f2ddd`;
`docs/models/local-registry-v1.md` `69e186cde66112f71d5aa5586c31190f76d9b831`.

This is not a trusted status pointer, durable anti-rollback mechanism, atomic
cross-process publication fence, model-use admission, or a decision on rights.
A caller must control incoming statuses and independently establish current
digest, protected revision floor and trusted time at use and publication.
No real key, trained weights, mail, CUDA, deployment or release was used.
Previously denied cleanup targets were not touched. FDEC-025 closure, D003,
real-model qualification and FDFiles activation remain open.
