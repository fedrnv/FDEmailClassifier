# FDEC-022 model admission boundary

Candidate base: `33ecba9`. The public low-level `inference::load` entry point
now requires an opaque `AdmittedModel`. External safe Rust code cannot construct
this type; no production constructor exists yet. The future model registry must
verify model integrity, use rights, consent and compatibility and protect the
verified bytes from replacement throughout native loading and use before it
creates one. The path wrapper itself does not provide those guarantees. This
preserves a closed production boundary while allowing the crate's own tests to
exercise a local technical model.

Local verification on the original Windows workstation:

- `cargo test --locked -p fdemailclassifier-core`: PASS, 11 unit tests and two
  compile-fail documentation tests, including the external construction and
  thread-transfer boundaries.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp inference`:
  PASS, four tests; the technical-model check was run separately.
- The explicit ignored technical-model test from `cpu-backend-progress-v1.md`:
  PASS, one real CPU load, tokenization and deterministic generation with the
  same locally generated random-weight fixture.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-cpp -- -D warnings`:
  PASS.

No model package has been admitted by this change. The real trained model,
GPU support, package-integrity enforcement, FDFiles integration, release and
the remaining FDEC-022 acceptance work are not claimed complete.
