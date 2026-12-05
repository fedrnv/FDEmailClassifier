# FDEC-268 verification

Published implementation base: `d71ad30`. FDTasks developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`;
native task admission remains qualified as 5.6. Checks used the Windows Rust
workspace and public, invented fixtures only. No hosted acceptance tests,
CUDA, trained weights, actual mail, deployment or release were used.

## Outcome and boundaries

`SelectedModelProfile` rejects an empty selection and supports all seven
nonempty combinations. Existing entry points select `FULL`; new Rust start
methods accept an explicit immutable profile. The worker verifies that the
loaded components match the requested profile, reserves one budget permit per
selected component and loads only those components. The protected bundle
still retains all three model snapshots; no full-runtime memory saving has
been measured and snapshot duplication is not addressed here.

Single-provider profiles use that valid provider's general fields; when both
are present the existing selected route and fallback remain. A security-only
profile produces an abstained general result with review action and can retain
actual specialist decisions. Without the encoder all security assessments are
unknown, regardless of claims in general-provider output. Errors and
cancellation fail closed. Model identity, prompt, issuer, grant, status,
installation and request binding remain in effect. A partial result fails the
legacy full-profile observation check and requires the exact expected profile
through `matches_observation_with_profile`; profile choice itself is not a
grant or quality qualification.

The legacy `SelectedOutcome.general` field retains its Rust type; for a profile
without general models it now contains empty topics, unknown priority and review,
and `general_available()` reports false. Existing full-profile behavior and
the existing public classifier composition contract remain unchanged. The new
selection has not been exposed through Python, applied to Q8/Q4 identities,
evaluated for actual classification quality, or connected to FDFiles.

## Focused checks

| AC | Command / evidence | Result |
| --- | --- | --- |
| AC-01, AC-02 | `cargo test -p fdemailclassifier-core runtime::selected::tests --no-default-features --lib` | PASS: 18 tests; the signed-fixture test is separately run below. All seven profiles were checked for selected loads, reservations, routed fields, unavailable security, error paths and cancellation. |
| AC-03 | `cargo test -p fdemailclassifier-core bound_result_matches_actual_signed_candidate_and_later_status --no-default-features --lib -- --ignored --exact runtime::selected::tests::bound_result_matches_actual_signed_candidate_and_later_status` | PASS: one test with the existing public synthetic signed fixture; a partial result matched only its exact expected profile, while full-profile checks remained compatible. |
| AC-01–03 | `cargo test --locked -p fdemailclassifier-core --features llama-cpp signed_snapshot_components_start_selected_cpu_runtime -- --ignored --test-threads=1` | PASS: one test on CPU with the pinned source and fixed random-weight technical GGUF. All seven retained-bundle role combinations used an injected synthetic loader; the actual public host constructor additionally started one- and two-role profiles and the existing full profile, with expected reservations, retained snapshots and release ordering. This is not a trained-model test. |
| Direct composition | `cargo test -p fdemailclassifier-core classifier::tests --no-default-features --lib` | PASS: 14 tests. |
| Existing synthetic consumer | `cargo test --locked -p fdemailclassifier-core --features synthetic-fixtures runtime::selected::synthetic::tests --lib` | PASS: one test. |
| Build and static checks | `cargo check -p fdemailclassifier-core --no-default-features`; `cargo check --locked --manifest-path bindings/python/Cargo.toml`; `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-cpp,synthetic-fixtures -- -D warnings`; `cargo fmt --all -- --check`; `git diff --check` | PASS. Python was checked as an existing consumer, not modified to expose profiles. |

The signed-fixture manifest SHA-256 was
`c8d7045b05638ee0a771300ae53049726e23a048dd587f6905c22a829fdffebc`.
The fixed technical GGUF SHA-256 was
`734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
the native CPU build used llama.cpp commit
`29b52d398b294509746ec0a3f28948a3107c0213` and disabled CUDA and Vulkan.
The first compile exposed three test assignments needing the new optional
component representation; they were corrected before the passing tests.
The first expanded native clippy check found an existing unnecessary drop of
a non-Drop fixture observation; it was removed and clippy passed, followed
by a repeat of the affected native test. The final change after testing only
corrected the runtime's model-count documentation.

Normalized source SHA-256 values:

- `crates/core/src/classifier/mod.rs`: `59268d8759dc384c86724a0a617dadb9791b8e47b5b4d2781a952664980dd5bb`
- `crates/core/src/runtime/selected.rs`: `2385a2e3d07bab8f284bc189628644888a35bb66c0e29baa30d81c34bb408b88`
- `crates/core/src/runtime/selected/synthetic.rs`: `d1bba83e28e532123f2c88e23465d4ae4d9b6317fa40a7f8ba1253dd19cd5e0b`
- `crates/core/src/runtime/selected/tests.rs`: `9374210a783df0e7bd2ccc330ccaf15146168db47c050b90f92aefea2092c089`
- `crates/core/src/runtime/selected/tests/observed_native.rs`: `d60caf6f31cb3a36fb12f0defedb0317b6b3cce541318998759cb83fbd790405`
