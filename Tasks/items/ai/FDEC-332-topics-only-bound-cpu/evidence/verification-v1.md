# FDEC-332 focused verification

Published claim **825cfc207fd042a84850c4bc674aca710add726f** and scope readiness
**194e6f9a009e71486ad4367ab6ffdc9c3f0b0a5e**. Tested and published source
**e63af2522379b64c63e042aaadf9fce5065062b8**, tree **00247044a030dba836d1bb72d17ca6bfc1129a95**, under FDTasks 5.13 policy
**195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a**.

The local environment was Windows x64, PowerShell, Rust 1.98.0 (88d9e12ae),
Cargo 1.98.0 (797e8a9bc), CPython 3.13.17, maturin 1.10.2,
CMake 3.31.6-msvc6, Visual Studio 2022 Build Tools and pinned llama.cpp
**29b52d398b294509746ec0a3f28948a3107c0213**. The build used locked dependencies.
The diagnostic wheel was built with
`maturin build --locked --manifest-path bindings/python/Cargo.toml --features native-cpu,synthetic-fixtures`
and installed into an isolated environment. Its SHA-256 was
**85461b137c7b5e30848b0e90ff2d3046300657c83efbea5b845ca671cf799059**.
Both Python package and native extension imports resolved from that installation.

- AC-01 and AC-02 passed with
  `python -m pytest -q -p no:cacheprovider --basetemp <disposable-local-path> bindings/python/tests/test_topics_runtime.py`.
  Three installed SDK cases covered guarded two-topic native generation and
  empty-EOS abstention, exact candidate snapshots after cache replacement,
  a separately signed unqualified candidate, wrong grant purpose and candidate
  signatures, stale, revoked, changed and rolled-back authority, identical-input
  request substitution, raw subject, body and HTML flag mismatch, cancellation
  before wait and after wait or binding, and bounded request timeout.
  Both envelopes used unknown priority and security and review action.
  The cache contained only the model and evaluated-prompt entries.
- AC-03 passed with
  `python -m pytest -q -p no:cacheprovider --basetemp <disposable-local-path> bindings/python/tests/test_host_runtime.py bindings/python/tests/test_bound_result.py bindings/python/tests/test_binding.py`.
  There were 24 passing cases, 56 passing subtests and three platform-specific
  skips. The full selected host used the existing synthetic signed fixture and
  `FDEC_EXPECT_SYNTHETIC=1`.
- AC-03 also passed the full selected compatibility checks in Rust.
  `cargo test --locked -p fdemailclassifier-core --features llama-cpp runtime::selected::tests -- --ignored --test-threads=1`
  passed all four full selected runtime cases. The serial run supplied the technical model plus its
  signed package for the native test and the distinct small signed fixture for
  the bound-result test.
  `cargo test --locked -p fdemailclassifier-core models::selected::` passed
  36 checks and skipped three requiring authenticated archive inputs.
  `cargo test --locked -p fdemailclassifier-ffi boundary::tests`
  passed all three C ABI boundary checks.
- Both Rust fmt checks, `git diff --cached --check` and the production task
  validator passed on the exact staged tree. The validator used the manual
  lifecycle path and the historical FDEC-093 proof matched exact LF bytes.

The acceptance model inputs were deterministic derivatives of the prior random
technical GGUF, SHA-256
**734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6**.
The installed feature admitted only the two exact test digests in the topic
route. The existing native vocabulary guard and CPU decoder executed both cases.
The production topic guard uses the retained provider 833 digest evidenced by
FDEC-024. All inputs and keys were public synthetic test data.

During focused verification the synthetic fixture generator was corrected for
its GGUF tensor count and vocabulary uniqueness. The feature expectation on
the Python compatibility command and the fixture variables and serial
execution on the ignored Rust command were corrected before acceptance.
Final independent verification belongs to the accepted D014 gate and review.
Disposable builds, fixtures and the isolated checkout are owned by this task
and are eligible for cleanup after verified publication.
