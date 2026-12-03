# FDEC-032 session-wide cancellation progress

The owner-approved task resumed from published source
`cca7ecfc6af48f58c252bb3ce99ef5b7807ce29e`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The earlier checkpoint proposed resuming FDEC-026 for an individual-request
handle. The current native overlap decision admits only FDEC-032 in D005 and
does not admit FDEC-026 while all three Epics are active. Rather than bypass
that boundary or change core scope, this candidate uses the existing selected
runtime's session shutdown from the already authorized Python binding.

The native binding now owns its selected runtime in a synchronized optional
slot. Submission holds that lock only through queue admission; waiting releases
both the lock and Python's GIL. `close()` removes the runtime, dropping it
outside the lock and signalling its active work through the existing core
shutdown. Closed or poisoned slots cannot start new work; close still releases
a poisoned slot and is idempotent. Python forwards close to the native handle
and clears its reference. Closing is session-wide: it affects active and queued
requests and native cancellation is cooperative. There is no independent
per-request cancellation handle or promise of immediate native termination.

Windows x86-64, Python 3.13.17, Rust 1.98.0, PyO3 0.23.5 and maturin 1.10.2:

- `cargo test --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --all-features session_tests`: PASS, three focused tests for
  shutdown signalling and post-close rejection, safe release after mutex poison,
  and dropping the session without holding its lock.
- Both the standard wheel and separately feature-gated synthetic test wheel
  were installed in the task-owned Python environment; seven Python unittest
  cases passed for each. The new Python concurrency case uses an explicit fake
  handle to verify wrapper close forwarding, cancellation while waiting,
  repeated close and rejection after close. It is not a test of a real admitted
  selected-model session. Other cases cover v1 validation, model-unavailable
  behavior, malformed Unicode privacy and synthetic feature isolation.
- `cargo test --locked -p fdemailclassifier-core --target-dir target/python
  runtime`: PASS, 14 existing local CPU tests, including generic runtime drop,
  selected-runtime request cancellation, backpressure and deadlines. These
  tests support the underlying behavior but do not by themselves establish
  end-to-end Python cancellation with an admitted selected model.
- `cargo clippy --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --all-targets --all-features -- -D warnings`, strict mypy on
  the two Python source files, `cargo fmt ... -- --check` and `git diff --check`:
  PASS. Wheel inspection confirmed the typing marker, native stub and one
  extension. Normal and synthetic wheel SHA-256 were respectively
  `76a5c2be66ba95413d33d9dcf4c2be76dfbee8cc31769cc8b8468a84fc01fba8` and
  `28ebe75964a8ad1fd9cd89d96a299b5b10e1c2eba98c618777ad3f63b8a82436`.

The previous cleanup rejection remains unresolved and none of its three exact
paths was retried or removed. The task is still incomplete: an actual Python
admission bridge and model authority are unavailable, independent cancellation
is not provided, and real selected-model Python behavior has not been tested.
No trained model, real mail, CUDA, deployment or release was used.

Next in a fresh task-scoped turn: refresh the owner-authorized D004/D005 state
and assess a dependency-ready route to an admitted local model and, if needed,
a genuinely independent cancellation handle. Preserve both signed-authority
and actual native scheduling boundaries; do not infer consent or bypass a
validator. Resume FDEC-032 for integration only after its concrete prerequisites
change. The existing synthetic build environment remains available.
