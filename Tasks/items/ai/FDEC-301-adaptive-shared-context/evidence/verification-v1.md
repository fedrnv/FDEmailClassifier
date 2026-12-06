# FDEC-301 verification

Source baseline: published claim `d0797f2`. FDTasks 5.7 developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.

## Result and boundary

The internal shared CPU worker can be started with an explicit small and large
context. Only `submit_context_checked` opts a request into adaptive handling;
ordinary `submit` and the existing fixed-context worker retain legacy behavior.
A request first uses the small session. Only an exact native context error
causes one whole-request retry at the larger context. The first result is never
published. The worker destroys the small owner before opening the large one,
then destroys the large owner and reopens the small one before returning the
result. Reopening reloads base and adapters, adding latency and potentially
causing a completed large attempt to expire while restoring the small session.
A failed reopen terminates the worker and rejects the result.

One observation chain anchors status digest, time and revision floor across
both attempts and both reopen boundaries; fresh signed documents are checked
before and after each open, each successful role and the completed request. The
same request control, deadline, input, settings, profile, snapshots, permits
and host guard are retained. The model-loading backend is not guaranteed to
interrupt immediately; resources stay held until it actually returns. Existing
budget accounting limits sessions and threads, not memory. The host must
reserve and enforce worst-case memory; security's token limit and producer
prompt limits still apply. No real mail, trained weights, rights grant, model
distribution, production service, FDFiles integration, pruning, CUDA or
release is included.

## Verification

- AC-01: isolated Linux CPU `fdec301-test-v2` ran `cargo test --offline
  --locked --release -p fdemailclassifier-core --features
  llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
  --lib shared_worker_adaptive_ -- --ignored --test-threads=1`: 7 passed.
  All seven role profiles exercised short input, a whole-input retry and return
  to small context; results matched the fixed large-context reference. The
  actual native guard, tokenization and security encoder ran, but general
  responses were a test-only fixed JSON stub. This is not a comparison of
  actual model generation. Lifecycle samples at observation boundaries showed
  at most one owner/base and zero owners before each reopen; they are not a
  continuous memory trace. A second overflow returned the distinct error after
  one retry, and unsafe input did not trigger a retry.
- AC-02: the same run covered changed/revoked status, rollback of time and
  revision floor, a source failure at restore, cancellation during reopen and
  restoration, queued requests, deadline, and test-injected cancellation just
  after native open. It verified that guard, permits and snapshots remain held
  while a blocked callback runs. `fdec301-test-v3` ran the same command with
  `shared_worker_adaptive_reopen_failure_closes_worker`: 1 passed, for injected
  failure before large open and before small restore. That fault is inserted
  before `open_native`; it does not simulate a partial C++ allocation failure.
  `fdec301-test-v4` ran the same command with
  `shared_worker_adaptive_rejects_unbounded_or_nonincreasing_context`: 1 passed.
- AC-03: `fdec301-compat-v1`, using the Linux release test executable with
  `--test-threads=1`, passed 3 `shared_route_` tests and four ignored technical
  fixture tests covering old shared-worker profiles, synthetic shared output,
  mixed legacy/strict queue and native F16 selected runtime. Windows `cargo
  test -p fdemailclassifier-core --offline --locked --lib
  runtime::selected::tests` passed 18, with 1 external-fixture test ignored.
  `cargo fmt --all -- --check` and `git diff --check` passed. Linux `cargo check
  --offline --locked --release -p fdemailclassifier-core --features
  llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch` passed without
  synthetic test components; the first non-test check passed with one existing
  internal dead-code warning, and the second passed after annotating it.

All Linux runs used root-private random technical Q8/F16 fixtures, nonzero
synthetic adapters and signed synthetic observations, with private networking,
4 GiB memory, no swap, at most two CPUs, 128 tasks and a bounded runtime.
The test-only output switch is process-wide; cases ran serially. Exact byte
identities of both changed source files were checked between Windows and Linux.
The seven-test run preceded the final test-only fault injection/config tests
and a dead-code annotation; production behavior and those test bodies were
unchanged. The added tests and non-test build were checked separately.

## Synthetic resource observations

Two separate isolated processes ran the same short synthetic input and the
same 1024-feature random Q8 fixture with all three roles, once each, using the
same binary and physical microbatch option. General output was the test stub;
neither request triggered a reload. After the request, `/proc/self/status`
reported the following single samples:

| Initial context | Process RSS | Process high-water RSS | Startup | Short request |
| --- | ---: | ---: | ---: | ---: |
| 1024 | 253,316 KiB (247.38 MiB) | 253,316 KiB | 835 ms | 33 ms |
| 2048 | 259,664 KiB (253.58 MiB) | 259,664 KiB | 822 ms | 31 ms |

The observed RSS difference is 6,348 KiB (6.20 MiB), 2.44% of the larger
sample. The systemd cgroup peaks were separately reported as 431.8M and
438.3M, including other accounting and cache; they are not process RSS. These
are single runs with uncontrolled cache and allocator state, synthetic weights,
short input and stub output. They do not measure real generation, adaptive
reload cost, production capacity, variance, quality or the trained model's
memory. FDEC-298's trained-model peaks had different completed work and remain
unsuitable as a controlled estimate. A matched short-only comparison of the
selected model and measured long-input retry is still needed before deployment.

Independent read-only agent `/root/integration_gap_review` reviewed the design,
implementation and test-only injection, and independently recounted the two
synthetic memory units and arithmetic. It found no blocking defect; it did not
run model tests. It specifically noted the general-output stub, single-run
memory limits and that the injected failure is before native allocation.
FDEC-280 Q8 security changes and prior Q4/positive-security limitations remain
open; none of these tests grants real-mail use.
