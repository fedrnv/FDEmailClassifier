# Evaluated manifest identity binding checkpoint

Candidate based on claim `aa26b8d960af7ede7ecdb8f76cd09ecab460d22c`. The
selected registry can derive the three GGUF identities, shared runtime
descriptor, specialist heads and calibration identities from the original
`fdec-model-candidate/v1` manifest format and bind them to its selected
classifier description. It rejects duplicate, unsafe, missing, malformed or
digest-mismatched records and checks recorded lengths against prepared immutable
snapshots before activation. A failed candidate leaves the active revision
unchanged. The caller must independently authenticate the expected manifest
digest and separately verify HMAC, current rights and compatibility.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- `cargo test --locked -p fdemailclassifier-core models::selected`: PASS,
  five synthetic tests and two explicit original-input ignores. Synthetic
  scenarios cover atomic activation, wrong manifest digest, duplicate and
  missing records, path traversal, modified description, inconsistent file
  length, retained active views, budget and concurrent updates.
- `cargo test --locked -p fdemailclassifier-core
  original_manifest_binds_selected_artifact_identities -- --ignored`: PASS.
  The original manifest, selected description and shared runtime descriptor
  were streamed directly from the previously authenticated local archive. The
  manifest matched independently recorded SHA-256
  `c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689`.
  Derived GGUF identities matched the manifest, and the original runtime
  descriptor matched both its raw and canonical identities. This check read no
  trained weights, keys or real mail and created no descriptor copy. It does not
  reverify the HMAC or independently read the listed model files.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS. Test-owned
  synthetic cache files were cleaned by their fixtures; the reusable build cache
  remains. No CUDA check or real-model inference was performed.

Git blobs in order: `crates/core/src/models/selected.rs`
`b22b5028c05ba58fcc070e8c33f97eb0168eba30`, `selected/manifest.rs`
`d286b4352b760aa64fbb6318e1c20b17383c90c7`, `selected/tests.rs`
`8f97231679cd815a176a508db4a51f20b1e8a0ea`, and models `README.md`
`0ee91c3fb6a518029d3873de554996a66fbe8861`.

Digest equality alone grants no model-use authority, licenses or probability
calibration. The manifest's HMAC is not verified by this component. Current
consent/review authority, original model admission, numerical qualification,
FDFiles integration, D003/D004 acceptance and release remain open.
