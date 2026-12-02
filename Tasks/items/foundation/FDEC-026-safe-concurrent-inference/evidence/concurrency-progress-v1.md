# FDEC-026 concurrency checkpoint

Candidate `170394b03df13f1417102931063a3cc3500f261a`, based on readiness
`a00d2431a5a9c6fc6cdc68e3ccf85b930e3f932d`; developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Windows x86-64 and Ubuntu 26.04.1 x86-64 used Rust 1.98.0. The lockfile and
all 11 changed source/test/document files had matching working-tree SHA-256
values across the two systems. The only model was the random-weight technical
GGUF SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.

One worker owns each model; a bounded nonblocking queue provides backpressure.
Shared process reservations limit runtime-managed model sessions, configured
CPU threads and requested GPU sessions. Requests have deadlines, cancellation,
and dropped requests/sessions signal cancellation. On a noncooperative backend,
waiters return promptly but a reservation remains until the worker really exits.
The upstream abort callback works inside CPU decoding; the adapter also polls
between GPU steps. No prompt or model output is included in runtime errors.

Windows local checks:

- `cargo test --locked -p fdemailclassifier-core --features llama-cpp runtime`:
  PASS, eight focused tests, one fixture test ignored and run separately.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp classifier`:
  PASS, six tests, including the missing-cancellation fail-closed boundary.
- The ignored `cpu_load_tokenize_and_generate_deterministically_on_technical_model`
  passed cancellation callback reset and subsequent CPU generation.
- The ignored `owned_cpu_session_runs_synthetic_message_with_technical_model`
  passed with synthetic message/model. Earlier runs passed, but one run with a
  30-second test deadline returned Timeout after 33.08 seconds. The test deadline
  was changed to 120 seconds and then passed in 9.73 seconds. Treat this check as
  FLAKY, not independent performance evidence; the cause of the outlier was not
  established. No product timeout or queue setting was changed to mask it.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`
  passed after correcting an initial `collapsible_if` lint failure.

On the owner-authorized Linux VPS:

- `cargo test --locked -p fdemailclassifier-core --features llama-vulkan runtime`:
  PASS, eight tests; two fixture tests ignored and run selectively.
- The ignored `vulkan_load_and_generate_on_technical_model` and
  `owned_vulkan_session_runs_synthetic_message_with_technical_model` tests
  passed with explicit Mesa lavapipe software Vulkan selection. The CPU native
  cancellation test and CPU synthetic-session test also passed locally.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-vulkan -- -D warnings`:
  PASS. `cargo fmt --all -- --check` and `git diff --check`: PASS locally.

The focused tests exercise 16 simultaneous producers against four available
queue slots, bounds and recovery of CPU/GPU reservations, cancellation while
queued and active, deadlines, startup timeout, noncooperative work, invalid
input and model-session teardown. They are bounded functional checks, not a
long-duration stress or physical GPU qualification. Vulkan execution here used
software only. Upstream does not guarantee aborting an in-flight GPU operation;
tokenization and model loading are also not hard-preemptible. A timed-out
request may therefore leave its worker and reservation active until the native
operation returns. No CUDA check, real email, trained weight, physical GPU,
production admission, mailbox action or release was exercised.

Formal FDEC-026 closure remains gated by active D003 and by the unresolved
timing variability described above. D004 software scheduling remains the
owner-authorized exception; actual model rights and integration gates stay open.
