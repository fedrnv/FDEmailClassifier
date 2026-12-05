# Python host startup timeout and candidate quota

This verification addresses the explicit limitation in `host-runtime-v1.md`.
It does not close FDEC-032, admit the trained model, establish rights or permit
real mail. No production Rust, Python binding or public SDK behavior changed.

## Controlled timeout

A Linux-only test compiles a test-directory C interposer into a private temporary
shared object and loads it only into an isolated child process. The ordinary
CPU extension has no synthetic exports. The interposer checks the worker thread
name and thread identity, the sealed `/proc/self/fd/` path and a call-stack
frame in the exact loaded extension's `llama_model_loader`,
`llama_model_load_from_file_impl` or `gguf_init_from_file` symbol range. The
ranges come from the actual unstripped extension's `nm` output. Missing symbols,
no interposition or ambiguous signals fail the test, not pass it.

A single pipe records monotonic timestamps: the child signals before invoking
the ordinary `PreliminaryNativeBundle.start_host_controlled` API, the interposer
signals inside the loader, and the child signals the timeout. The loader must
be blocked before the earliest possible three-second timeout. After the
`TimeoutError`, the test confirms that the consumed bundle cannot be used,
drops all Python candidate/bundle/bound-method references, forces garbage
collection and requires a new `prepare_candidate` to raise `BusyError` while
the worker is still blocked. After the parent releases the barrier, the test
requires a new candidate and bundle, a successful ordinary native startup,
idempotent close, and eventual successful preparation again. A subprocess
watchdog prevents a failed test from leaving its worker in the parent process.

The manifest, description, public issuer, signed grant/status and random GGUF
are SHA-256 pinned in the test before use; the checked document bytes are the
bytes passed to the SDK. The immutable manifest binds all three model roles to
the same random GGUF SHA-256
`734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
the core verifies snapshots against that manifest. No user text or trained
weights are used. The injected barrier is deliberately a test-only delay; this
is not a measurement of real model loading speed.

## Results

- Authorized Linux VPS, CPython 3.13.5, ordinary prebuilt native CPU extension
  SHA-256 `edcda3324040434ccd3cde0aab4d9911198426fda0371932f5d76971035763a1`:
  the existing positive `test_host_runtime.HostCpuFixtureTests.test_real_native_worker_and_quota_lifetime`
  passed first (one test, 4.683 s), showing that the pinned synthetic fixture
  can start and close normally without the interposer.
- The isolated `test_host_startup_timeout.HostStartupTimeoutTests.test_native_loader_timeout_retains_python_quota_until_worker_exits`
  passed (one test, 7.030 s) on the same Python, extension and fixture. The
  interposer verified the native loader frame; all timing, timeout, busy,
  post-release restart and close assertions passed. The extension's candidate,
  library and relevant core source identities matched the current checkout.
- Windows CPython 3.13 ordinary CPU environment: `python -B -m unittest
  discover -s bindings/python/tests -p 'test_host*.py' -v` passed four tests
  and explicitly skipped two fixture/platform-dependent tests, including the
  Linux-only timeout test. The ordinary extension exposed no `_synthetic_`
  functions. The prior normal Windows wheel contains neither new test file;
  the build configuration packages the `python` directory, not test sources.
- Local native 5.6 execute admission passed after revalidation. A prior v3
  readiness attempt correctly rejected stale source after review changes; v4
  bound the final test source. `git diff --check` passed. An independent agent
  reviewed ordering, identity, Python reference release and subprocess bounds;
  it also compiled the C syntax with warnings denied, but did not run the full
  integration test. Its identified timing and fixture-race issues were fixed.

Limits: the direct timeout test is Linux-only and requires an unstripped normal
extension, `nm`, a C compiler and the exact public fixture. It proves retention
while the controlled loader is blocked and release after that worker returns;
it does not demonstrate that a native call can be interrupted, predict behavior
of an indefinitely stuck call, qualify Windows timeout behavior or assess the
selected trained model. The same real-data, rights, mailbox authority, D003/D004,
CUDA and release gates remain in force.
