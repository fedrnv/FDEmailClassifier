# Selected general route checkpoint

Candidate based on published claim `4bd5bb3e55d79cd586d27ce91bf6103a55dd95a0`.
The previously authenticated private evaluated-package manifest binds
`classifier.json`, SHA-256
`5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249`.
Its selected general route names `833_step650` for topics and `1234_step960`
for priority and suggested action. It identifies separate spam and phishing
specialists and permits fallback. The selected providers, archive identity and
the limits of historical authentication are recorded in FDEC-087 evidence
`selected-provider-training-evidence-v1.md` and `original-host-evaluated-model-v1.md`.

The new function composes only the general fields of two independently
supplied, valid classified outcomes. It requires both inputs and rejects
fallback, invalid, unknown, abstained and missing inputs. Its output has no
security fields, cannot serialize as a v1 classification, and does not attest
provider identity, equal input, model admission or processing authority. The
caller must establish those bindings. The selected recipe's exact fallback and
specialist execution remain unimplemented; this is not the final classifier.

The authenticated selection verification records the original routing-study
program's SHA-256, but the inspected training-evidence and return archives,
the two provided producer Git bundles and the checked project directories on
the owner-authorized VPS did not contain that program. The selection closure
commit `0f759d74152a9c88ca2c1be994ff2dcf3a619c10` was absent from those
local stores; a direct GitHub fetch returned `not our ref`. The contract's
`allow_fallback` boolean alone does not establish exact fallback behavior.
This bounded search does not assert that the original source no longer exists.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- `cargo test --locked -p fdemailclassifier-core classifier`: PASS, ten tests.
  The new scenarios run two synthetic classifier responses through the
  evaluated-prompt path, verify the recorded field routing and reject invalid,
  missing, unknown or safe-fallback outcomes.
- `cargo test --locked -p fdemailclassifier-core --doc`: PASS, three compile
  checks, including absence of a general-provider security field.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS.

Candidate Git blobs: `crates/core/src/classifier/mod.rs`
`875d5011e8803d4c2d47fa1ed1bce9a2813b0949`; `classifier/tests.rs`
`5704fe2779e1d4a96730a13856f03b438d623ce8`. No private text, real mail,
trained weights, CUDA or actual model inference was used. Current authority,
full model admission, fallback semantics, specialists, D003 and D004 formal
acceptance remain open; no FDFiles activation or release is claimed.
