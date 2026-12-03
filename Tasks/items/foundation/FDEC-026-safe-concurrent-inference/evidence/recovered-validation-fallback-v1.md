# Recovered validation fallback in the selected runtime

Published resume `348d3df`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The owner supplied the original validation study, whose SHA-256 matched the
previously recorded identity `5b409fc191267bd0d240d8f7c42dac762154e13e57b1fd519c84c41874348f7e`.
Its composition rule was inspected and exercised in isolation on five synthetic
cases; the private study itself is not part of this public change.

The selected runtime now attempts the normal two-provider composition first.
If either completed outcome is unusable, it tries the topic provider as the
first valid source of all general fields, followed by the priority/action
provider. Each candidate passes the existing full status, origin, attempt-count
and classification-schema validation. If neither candidate is usable, no
classification is returned. The security encoder, heads and calibrations
remain independently evaluated; a general provider's security fields cannot
replace them. No suggested action is executed.

The recovered study does not specify native backend errors, input limits,
timeouts or cancellation. The runtime keeps these cases fail-closed rather than
claiming identical historical error handling. The implementation therefore
does not establish complete parity or make old held-out quality metrics evidence
for this runtime's failures. The previous conservative checkpoint remains
immutable history, superseded for these completed-outcome cases by this change.

Windows x86-64, Rust 1.98.0, synthetic models and messages only:

- `cargo test --locked -p fdemailclassifier-core runtime::selected::tests --lib`:
  PASS, nine tests. Both provider roles were checked against malformed, unknown
  and abstained completed outcomes; surviving-provider topic, priority and
  action fields and separate specialist decisions were checked. Backend
  unavailability and context limits in both roles return an error, and the next
  request succeeds. Both unusable outputs, cancellation, deadline, queue
  overflow, resource limits and isolation remain covered.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS.

Reviewed canonical LF SHA-256:

- `crates/core/src/runtime/selected.rs`: `f7ab9e6ef307e30dd555eec5a646de8c42c59a1b9ef32b7e99405cf11cd277f0`
- `crates/core/src/runtime/selected/tests.rs`: `68d94fa046e613555b793ce0937f26455766480bcc6a748b7ebec6ccd6fada17`
- `crates/core/src/runtime/README.md`: `5b78fb3f7e80a49c5c1903e90f07723a1805732073013d76c2c7b60a51ae3e90`

This is software-only progress. No actual-model admission, numerical parity,
real-mail processing, CUDA, FDFiles activation, task closure or release is
claimed. Existing caches were reused; prior policy-rejected cleanup targets
were not touched.
