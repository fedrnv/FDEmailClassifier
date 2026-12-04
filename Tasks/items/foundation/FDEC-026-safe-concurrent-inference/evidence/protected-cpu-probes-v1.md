# Protected synthetic CPU component probes

Published execution base: `d3a6afe`. Developer policy SHA-256:
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
This continues the owner-approved D004 software overlap and does not issue
model admission or qualify trained weights, rights, mailboxes or release.

The existing ignored test now calls the native CPU model separately through
each of the two protected prepared provider leases. A test-only adapter passes
the retained prompt descriptor to the ordinary evaluated classifier, delegates
its guard, tokenization and generation to the native model, observes the exact
rendered synthetic input, and limits random generation to two tokens. Both
calls reached generation with the expected prompt and gave equal outputs for
the identical test weights. Equality is a consistency check, not a quality
claim or an independent generation reference. The adapter does not validate
random output as a classification.

The encoder is loaded through its own protected lease and its 32 synthetic
features are within 0.02 of the existing independent PyTorch CPU reference.
The normal security feature API fails closed on this random technical model;
its 32-element vector is rejected by both 1024-input heads. Separately, fixed
1024-element synthetic vectors exercise the prepared heads, corresponding
calibrations and a cross-head mismatch. These are separate probes, not a
successful head evaluation of the 32-element encoder output.

The existing test then starts the real selected runtime with the protected
components, verifies retained leases and budget/session release, and observes
a static failure for special-token input. The new direct provider and encoder
probes run before runtime startup: this test does not show successful complete
selected-runtime classification. All three GGUF roles and both prompt
descriptors have identical fixture bytes, so it cannot detect swapping
different actual roles or prompts. Linux uses a sealed descriptor path and
Windows an exclusive handle. The new changes have not been tested on Linux;
the earlier Linux evidence covers the prior test only.

## Verification

- Windows CPU, Rust 1.98, pinned local llama.cpp, fixed random-weight technical
  GGUF SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`:
  `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  signed_snapshot_components_start_selected_cpu_runtime -- --ignored
  --test-threads=1`: one passed, on the final source.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  runtime::selected::tests --lib`: 14 passed, four explicitly ignored. The
  changed ignored test was run separately above.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features
  llama-cpp -- -D warnings`, `cargo fmt --all -- --check` and `git diff --check`
  passed on the final source.
- Independent read-only model-session review identified the need to observe
  the real rendered descriptor and clarified the limits above; the reviewer
  did not run tests, review rights, or authorize deployment.

Only public test signing keys, synthetic inputs and random weights were used.
Actual-model compatibility, independently trusted current authority, private
inference rights, FDFiles integration and release remain open. No CUDA, trained
weights or real mail were used. Existing unique artifacts and previously denied
cleanup targets remain untouched.
