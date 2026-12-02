# Selected manifest HMAC verification

Candidate based on claim `b04f7c6a6251833c9674d695612d2657b0bd3c8d`. The producer `training/export/common.py` signs canonical JSON without `hmac_sha256`, prefixed by `fdec-model-candidate/v1` and a NUL byte, using HMAC-SHA256 with a 32-byte key. The registry now offers a separate authenticated manifest selection path. Its caller supplies the trusted key; a signature does not establish key ownership, current consent, licensing, model qualification or inference admission. The existing independent-digest path remains explicitly distinct.

The supported signing input is canonical ASCII JSON with integer numbers, optionally followed by one newline. A parse/serialization equality check rejects duplicate members and other ambiguous or noncanonical forms. The original selected manifest is ASCII, canonical and contains no floating-point numbers; a direct test of those original bytes reached HMAC verification and rejected an unrelated synthetic key. This is not a successful verification of the original signature.

## Verification

Windows local CPU; no trained weights, project keys, real mail or CUDA. An independently generated Python `json.dumps`/`hmac.new` vector with a synthetic key passed. `cargo test --locked -p fdemailclassifier-core producer_hmac_vector_and_ambiguous_json_fail_closed` and `cargo test --locked -p fdemailclassifier-core authenticated_manifest` passed, covering wrong keys, changed bytes, duplicate fields, noncanonical whitespace, unsupported numbers and non-ASCII input, and preservation of an existing selection. `cargo test --locked -p fdemailclassifier-core models::selected::tests` passed eight tests with two original-input tests ignored. The same selected tests passed with `--features llama-cpp`.

The ignored `original_manifest_accepts_supported_canonical_form_before_rejecting_test_key` passed when the hash-identified original manifest was streamed from the authenticated local archive directly to the test process; no file copy, weight, or project key was used. `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`, the same command with `--features llama-cpp`, `cargo fmt --all -- --check`, and `git diff --check` passed. Synthetic fixture cleanup is handled by the test-owned cache; reusable build caches remain.

The pinned new `hmac` 0.12.1 dependency declares MIT OR Apache-2.0; its added `subtle` 2.6.1 dependency declares BSD-3-Clause. Full release licensing and third-party notice checks remain separate.

Git blobs: `Cargo.lock` `b10e48d00b49372c2a87742fc33354d30af4b1a0`; `crates/core/Cargo.toml` `230dc9eb6b418431937bd286f5ef0cbdb0e9b6b2`; `crates/core/src/models/selected/manifest.rs` `1a4095237e389869ab29a8d744137f0b9dc9dd8a`; `selected/tests.rs` `eb8b5038785a4c9416c2a4947d3bb2def1fbc63a`; `models/README.md` `112a1dbd9a57fc4d9dc3164d9343464818a6db95`. This is progress evidence, not release acceptance.
