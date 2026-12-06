# FDEC-300 verification

Source baseline: published claim `402da7d`. FDTasks 5.7 developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.

## Result and boundaries

An opt-in crate-private shared-worker request now carries a request-scoped
`NativeContextLimit` diagnostic from the two bound general roles or the
security guard and encoder. Only a native `InferenceError::ContextLimit`
produces it. Legacy worker requests, public `RuntimeError`, public wait methods,
F16 behavior, security thresholds and fallback contracts remain unchanged.
A strict error terminates the whole request; an observed cancellation or
expired deadline takes precedence. No automatic retry, text truncation, real
mail, trained weights, production admission, rights grant, deployment or
FDFiles integration is included.

A native operation error invalidates the retained observation before its
post-operation check. Therefore the diagnostic does not establish current
status or permission to retry; a future retry needs independently trusted,
fresh observations and complete verification. The worker keeps existing
before/after checks for successful operations and the final full-request check.
A changed after-status in the tests is rejected by the observation digest
anchor before signature revalidation, so that case is not evidence that the
signature verification itself was reached.

## Acceptance verification

- AC-01: Windows `cargo test -p fdemailclassifier-core --offline --locked
  --lib classifier::security::tests`: 9 passed. The added synthetic encoder
  checks guard/feature context, unsafe/invalid input, backend error,
  cancellation and deadline, length limits, and unchanged legacy success and
  error mapping. FDEC-299 general guard/tokenizer/generation tests were rerun:
  `cargo test -p fdemailclassifier-core --offline --locked --lib
  classifier::tests`: 18 passed.
- AC-02: On the authorized Linux CPU VPS, `fdec300-test-v1` ran the feature
  set `llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures`
  with `cargo test --offline --locked --release -p fdemailclassifier-core
  --features <features> --lib shared_route_ -- --test-threads=1` (3 passed)
  and the same command with `shared_context_is_request_scoped` (1 passed).
  The actual private-qualified synthetic worker ran the same command with
  `shared_worker_strict_ -- --ignored --test-threads=1`: 4 passed. It exercised
  each role and mixed profiles, simultaneous queued legacy/strict requests,
  invalidation after context error and fresh recheck, and revoked observations
  before/after each role with positive controls and call counts. The required
  synthetic tuple guard is asserted rather than silently skipped.
- AC-02 queued cancellation: `fdec300-test-v3` ran the same feature command
  with `shared_worker_strict_queued_cancel -- --ignored --test-threads=1`: 1
  passed. It cancelled the queued strict request, completed the active legacy
  request and a later request, establishing that the queue drained. It does
  not separately prove the exact native instruction at which cancellation ran.
- AC-03: `fdec300-compat-v1` used the same Linux release test executable and
  `--ignored --test-threads=1` for `shared_worker_runs_all_profiles_and_never_issues_legacy_binding`,
  `shared_worker_all_profiles_compose_with_synthetic_general_output`,
  `shared_worker_security_and_fresh_observations`, and
  `signed_snapshot_components_start_selected_cpu_runtime`: 4 passed. The first
  three cover the legacy shared route and the last uses the fixed random F16
  fixture. Windows `cargo test -p fdemailclassifier-core --offline --locked
  --lib runtime::selected::tests` passed 18, with 1 ignored external-fixture
  test. `cargo check -p fdemailclassifier-core --offline --locked`,
  `cargo fmt --all -- --check`, and `git diff --check` passed.

The Linux runs used root-private random technical Q8/F16 fixtures, nonzero
synthetic adapters and synthetic signed grants, isolated with private networking,
4 GiB memory, no swap, at most two CPUs, 128 tasks and a bounded runtime.
The tuple guard was bound only to the technical fixtures. Eight changed source
files were byte-compared against the Windows candidate after the final test
addition. The original four strict worker tests and legacy compatibility tests
ran before the final test-only addition; production code and those test bodies
were unchanged, and the added cancellation test was rerun on the final source.

Independent read-only agent `/root/integration_gap_review` reviewed the design
and diff. It requested explicit private-guard qualification, mixed-queue,
revocation, positive-control and retained-observation checks; these were added
and passed. It found no blocking defect; it did not run the tests. The final
queue-draining assertion addresses its observation that a cancelled waiter can
return before the worker consumes the queued item.

## Reconciled local build attempts

The first Linux build script had Windows line endings and cargo rejected an
argument. The second copied CMake cache referred to the old source path; a new
build target corrected that. The third target lacked owner-only permissions;
setting umask 077 corrected that. The fourth build exposed one missing argument
in an existing test after the signature change; the test was fixed. Builds v5
and v6 passed, followed by the declared tests above. These failures and fixes
are retained in the private systemd journal. None used private model weights
or real mail, and none was repeated unchanged.

The synthetic evidence does not establish model accuracy, current real-mail
rights, production capacity, or that a smaller context safely fits all inputs.
FDEC-280 Q8 security differences and earlier Q4/positive-security limitations
remain unresolved. Next work must design bounded larger-context handling and
fresh authorization before any retry; FDFiles integration follows optimization.
