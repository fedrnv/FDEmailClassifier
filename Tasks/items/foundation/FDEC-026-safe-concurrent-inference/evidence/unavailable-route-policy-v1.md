# Conservative selected-route policy for the 1.0 candidate

Published resume baseline `30d329f`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The owner asked to continue without `study-routing-on-validation.py` because
the Mac is currently unavailable. The 1.0 software candidate therefore uses
the already implemented conservative route: both selected general providers
must produce valid classified results for the same request; otherwise the
request returns an error and does not publish a category. Security analysis
does not run for an incomplete general route. The next valid request can run.
This does not claim that the original fallback behaved the same way.

The selected package's `allow_fallback` value permits fallback but does not
specify its historical semantics. No provider output is substituted for a
missing one, and no unknown, abstained, malformed or unavailable result is
presented as a classification. The FDFiles integration must preserve the
message as unclassified and must not perform an automatic action. The existing
error behavior was retained; this change adds focused verification and records
the chosen policy. Prior evaluation metrics do not independently establish the
quality or frequency of this changed failure behavior. Current model authority,
rights, actual-model evaluation, numerical parity and release remain separate.

Windows x86-64, Rust 1.98.0; synthetic email and fake CPU providers only:

- `cargo test --locked -p fdemailclassifier-core
  runtime::selected::tests::selected_route_fails_closed_for_either_provider_and_recovers
  --lib`: PASS, one scenario covering both provider roles and four failures
  each: unavailable, malformed, unknown and abstained. No incomplete request
  reached the security encoder, and each following valid request classified.
- `cargo test --locked -p fdemailclassifier-core runtime::selected::tests --lib`:
  PASS, nine selected-runtime tests, including cancellation, queue limits,
  isolation, deadlines, resource cleanup and the new route-policy scenario.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS. No real mail,
  trained weights, Mac, CUDA, deployment or release was used.

Canonical LF SHA-256 of the reviewed files:

- `crates/core/src/runtime/selected/tests.rs`: `31ae596676c40da62ee27c5794496ec0bd9438dc0627b1606f92af352fa7f2e0`
- `crates/core/src/runtime/README.md`: `049c30feac98dc6d84f1381fe80c20d91dbd14d3d9de0335e8f736bc4c816059`

No old routing file is required for this conservative implementation. A future
change to a different fallback requires its own tests and qualification. This
checkpoint does not close FDEC-026 or the D003/D004, model-admission and release
gates. Existing build caches were reused; prior policy-rejected cleanup targets
were not touched.
