# Selected-runtime request/result binding checkpoint

This checkpoint prepares a Rust interface for the requested FDFiles integration.
It does not issue model admission, start a production classifier, establish
rights or process real mail. The task was resumed by the published owner at
`1416533`; its approved D004 software overlap does not authorize task/Epic
closure while D003 remains unresolved.

An admitted selected bundle must now carry immutable execution identities. The
new identity can be derived from an opaque retained-candidate v2 observation and
contains the manifest, description, installation, issuer, grant/evidence,
language and all nine retained component digests. The runtime rejects a bundle
whose bound language differs from its configured language. Each bound request
has a unique opaque receipt, available once; its successful output is opaque
and non-cloneable. Consuming the matching receipt and output checks the exact
normalized subject and body using a domain-separated, length-prefixed digest
that remains private to the Rust object. Identical inputs from different
requests or sessions cannot exchange receipts. No message text or input digest
is logged or serialized by this interface. The old unbound API remains usable.

The associated result can compare its identity with a later, newly verified
observation of the same grant and components. This comparison does not establish
that the observation is current or trustworthy, determine rights, issue a grant,
or provide a database publication fence. One-time receipt binding is not itself
one-time publication: the result can be inspected repeatedly. Cancellation or
deadline expiration after an output was handed to a caller cannot retract it.
The FDFiles supervisor must own the exact request and receipt with its captured
mail lease, consume them once, and recheck cancellation, current status and the
lease in the final publication transaction. Its current duck-typed raw-result
handoff does not prove this link.

Most importantly, there is still no production constructor for
`AdmittedSelectedBundle`. The new identity is an internal field of that bundle;
the future authorized admission constructor must prove that every actual native
model, prompt, specialist head and calibration is from those same immutable
snapshots. A matching observation alone does not establish that fact. The
existing native startup test constructs its bundle only inside a test.

## Verification

- Windows, Rust local CPython-independent core: `cargo test --locked -p fdemailclassifier-core runtime::selected::tests --lib` passed 14 tests; one signed-fixture case is explicitly ignored in the default invocation.
- The ignored test was run separately with `FDEC_TEST_BOUND_FIXTURE` set to the directory made by `python -B crates/core/tests/prepare_bound_runtime_fixture.py <new-absolute-directory>` in CPython 3.13.17 with cryptography 50.0.2. It passed on Windows and Linux. It uses only fabricated records and public deterministic test signing seeds, not project credentials. It validates `from_observation` and `matches_observation` with actual v2 signatures, a later unrevoked status, a different grant, manifest, description, language and issuer. The fixture generator binds its source to synthetic Python fixture Git blob `82531fc8e4a53428979be77ecb32693d6f7f7e0c`; its synthetic manifest SHA-256 is `c8d7045b05638ee0a771300ae53049726e23a048dd587f6905c22a829fdffebc`. It refuses an existing output directory, verified without changing its manifest.
- `cargo test --locked -p fdemailclassifier-core --doc` passed one ordinary and nine compile-fail doctests, including privacy/non-clone constraints. `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`, `cargo fmt --all -- --check` and `git diff --check` passed.
- Windows `cargo test --locked -p fdemailclassifier-core --features synthetic-fixtures runtime::selected::tests --lib`: 14 passed, one signed-fixture case ignored and run separately. With the pinned llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`, `cargo test --locked -p fdemailclassifier-core --features llama-cpp runtime::selected::tests --lib` passed 14 and ignored three explicit fixtures. The existing ignored `windows_integration::selected_registry_stages_and_starts_complete_windows_runtime` passed separately with the random technical GGUF SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`. This demonstrates CPU native startup and teardown, not an actual classification or evidence of a trained model.
- Linux on the owner-authorized pinned-host VPS: the same focused default and `llama-cpp` sets passed 14 tests each; the signed candidate case passed separately both with and without `llama-cpp`. The exported Linux source had identical test files and functional Rust code; `selected.rs` SHA-256 `46751f389c111bb1aa9231e66caf2bb61910a3683159cd24a2de4900f80ce5b9` differs from the final Windows file only in later explanatory documentation comments. The native source remained the same pinned upstream revision.
- `cargo check --locked --manifest-path bindings/python/Cargo.toml` passed with normal and `synthetic-fixtures` features using CPython 3.13.17. This confirms compatibility; the new bound result is not yet exposed to Python.
- Independent agent review identified the need for real signed-observation fixtures, body-only and length-prefix cases, and explicit limits on component provenance, one-time publication and cancellation. The additional tests and documentation address those findings. The reviewer did not execute tests.

An initial focused test returned `Busy` because the compatibility test reused a
one-slot queue before its cancelled request was drained; its synthetic queue was
changed to two slots and the affected suite passed. A later fixture test failed
to compile due to an inferred temporary reference lifetime; an explicit `&str`
argument fixed it and the test passed. The first Linux source-export patch check
found CRLF line endings; normalization in that isolated export fixed it. Reusing
an existing CMake target failed because it referred to a different source path;
an isolated target compiled and passed. No failed check was rerun unchanged.

The repository-source SHA-256 identities below use LF-normalized bytes:

- `crates/core/src/runtime/selected.rs`: `f0e6b0d5400b272fc509df085bfd7668c40647109f15381087fb27bc86332488`.
- `crates/core/src/runtime/selected/tests.rs`: `391c3d60d6a7307a304b1fe0e6a81d399e0bb463a66325b2ead7fcabb9e0b728`.
- `crates/core/src/runtime/selected/tests/windows_integration.rs`: `099d1288a996f0f9c023703ac6b89a66ac40a83ba28ed96292b57016cf0ac14b`.
- `crates/core/tests/prepare_bound_runtime_fixture.py`: `c5601f58e5f843d2e2a5b3c18ea3a16d887755fcf8a4ca460b09f79dab35cf01`.

The disposable synthetic fixtures and isolated Linux source export/build are
retained for reproducibility and subsequent integration. No trained weights,
real messages, project keys, CUDA, live deployment or release were used.
Previously rejected cleanup targets were not retried.
