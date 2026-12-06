# FDEC-299 verification

## Scope and result

Added a crate-private, opt-in evaluated and controlled general-classifier
operation with a distinct `NativeContextLimit` signal. It reports only the
native `InferenceError::ContextLimit` actually returned by the prompt guard,
tokenizer or generation. Strict generation stops without producing a fallback
or trying another generation. A stop observed after a native operation and at
the strict return boundary takes precedence. The legacy public paths still use
the original error and fallback semantics. The signal does not identify the
cause of overflow or authorize retry or model use.

This change does not connect the strict operation to the security encoder,
shared worker or public API; it does not automatically retry, lower resource
usage, change prompts, model thresholds, weights or admission. No real email,
private model material, pruning, CUDA or FDFiles integration was used.

## AC-to-verification

- AC-01: `cargo test -p fdemailclassifier-core --offline --locked --lib
  classifier::tests` passed, 18 tests. Synthetic models independently return a
  native context error from guard, tokenization and generation; the strict
  operation reports it and stops, while legacy guard/tokenization map to the
  previous input error and legacy generation may retry and succeed.
- AC-02: the same tests cover cancellation and deadline observed during each
  native operation, prior expiry, byte and descriptor limits, truncation,
  invalid input, backend and generation failures, malformed output, and
  successful strict/legacy results. Stops observed after native calls take
  precedence; no claim is made about cancellation racing after the last check.
  The deadline test uses a one-second interval and preconstructed fixtures to
  reduce scheduler sensitivity, but cannot eliminate scheduler pauses.
- AC-03: all classifier tests passed; the broader pre-final-test-adjustment
  `cargo test -p fdemailclassifier-core --offline --locked --lib` passed 121
  and ignored 4 tests requiring external fixtures. `cargo check -p
  fdemailclassifier-core --offline --locked`, `cargo fmt --all -- --check`, and
  `git diff --check` passed. The final change after the broader test was only a
  test deadline interval and fixture setup; the focused suite was rerun.

Independent read-only agent `/root/integration_gap_review` reviewed the diff
and found no blocking defect. It requested tests for deadline during each native
operation and matching successful strict/legacy output; both were added and
passed. The reviewer observed scheduler sensitivity with a 30 ms deadline; the
interval was increased to one second and fixture construction moved before it.
The reviewer did not execute tests independently. Native worker transport,
security encoder context signals, renewed authorization and safe bounded larger
context handling require separate work before any retry can be considered.
