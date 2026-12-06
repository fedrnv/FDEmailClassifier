# FDEC-293 verification

Source baseline: published claim `83217f5`. FDTasks developer policy SHA-256:
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The changed source identities are listed below.

An internal CPU worker now creates and retains the non-Send quantized shared
session within its own thread. It routes the selected general roles and the
unadapted security encoder through the existing composition semantics. Security
heads and calibration are parsed from the same retained candidate. Bounded
owned observations permit a host to supply separate snapshots before and after
each operation and after the full request; a changed status within the request
fails closed. Host quota, snapshots and runtime permits remain owned until the
worker and native contexts exit, including a startup timeout. The old result
binding is disabled for this worker because it identifies only the original
model, not the quantized derivative.

For a selected general role the internal worker rejects contexts below 1,024:
the classifier reserves 512 output tokens in addition to the prompt. The 1,024
boundary was exercised with a synthetic prompt, not the selected trained
model's prompt. It does not guarantee that longer inputs fit; the declared
maximum of 2,048 prompt tokens plus 512 output tokens may require 2,560. The
existing F16 path and security-only context limits are unchanged.

## Verification

Linux tests ran on the owner-authorized CPU VPS in isolated systemd units with
private networking, restricted address families, a 4 GiB memory cap, no swap,
up to three CPUs and bounded runtime. Fixtures were the hash-checked random
technical Q8 models and synthetic adapters from FDEC-292; no trained model or
real or historical email was used.

- `cargo test --offline --locked --release -p fdemailclassifier-core --features
  llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
  --lib shared_worker_ -- --ignored --test-threads=1`: **11 passed** in an
  explicitly qualified synthetic tuple build and **11 passed** in the default
  build. Three tests requiring qualified tuples returned early in the default
  build; its remaining tests verified default denial and lifecycle behavior.
  The private build exercised all seven profiles through the real worker,
  real tokenizer guards and a 1,024-feature synthetic security encoder. For
  successful general outputs it used an explicitly test-only fixed JSON stub;
  this is a route test, not native generation or an accuracy result.
- A separate test with the stub disabled observed a test-only C++ counter just
  before `llama_decode` on the random Q8 general role, then requested
  cancellation. It confirms entry into native decode and a subsequent cancel
  request, but not that cancellation occurred inside or interrupted decode.
  A long synthetic input returned `ClassificationFailed` without entering
  decode; that observation does not independently identify the exact token
  count or failure cause.
- General profiles rejected 511, 512 and 1,023-token contexts before native
  load and accepted 1,024 in the synthetic tests. Security-only accepted 512.
  Queue saturation, cancellation, changed startup status, partial budget
  acquisition, rejected legacy binding and cleanup were exercised. Startup
  timeout tests held the source before opening and after a native context was
  already open; both retained quota and snapshots until the worker exited.
  They do not prove cancellation inside a long native open.
- The real synthetic security-only worker produced the expected synthetic
  spam/phishing decisions, and revoked or changed observations prevented a
  result. Separate mock-route tests passed **2/2** for composition across all
  profiles and missing/changed observations at each boundary; one capacity
  test rejected overallocated owned status/grant buffers. These mocks do not
  establish signature verification or model quality.
- FDEC-292's direct guarded-role suite passed **5/5** with the synthetic tuple
  list, including a new security-decision panic/invalidation test. Four
  independent compile probes again rejected sibling attempts to forge a
  prompt or obtain private native state. The original F16 shared native suite
  passed **4/4**; the original selected F16 worker test passed **1/1** before
  the later test-only decode counter was added. A Linux shared-feature release
  build without synthetic fixtures, Windows `cargo check --offline --locked -p
  fdemailclassifier-core`, targeted Rust formatting and `git diff --check`
  passed. The first test build failed on an inferred generic type after the
  owned-observation change; the type annotation was corrected before the
  affected tests passed. One final comment-only correction clarified that the
  1,024-token check used a synthetic template; functional inputs are unchanged.
- Independent session `/root/integration_gap_review` reviewed the design and
  final diff. Its findings on resource-release order, startup observation
  rollback, owned-buffer capacity, panic invalidation and context size were
  addressed. It did not run the tests. The worker inherits the existing
  runtime behavior that an already computed result can be delivered after
  runtime destruction; shutdown cannot retract an already finished result.

Host-provided issuer, status freshness, rollback protection across requests and
restarts, and atomic publication remain external obligations. No real-mail
permission, current production grant, derivative result identity, quality,
security accuracy, complete-service capacity, deployment or release is proven.
FDEC-280's Q8 security decision difference and the Q4 invalid-output and
phishing findings remain unresolved.

## LF-normalized changed source SHA-256

| Source | SHA-256 |
| --- | --- |
| `crates/core/src/inference/mod.rs` | `08be0cc2f85be8effc5d2a8e7343a25188467def37d753075db89fed3be3d2be` |
| `crates/core/src/inference/native.rs` | `1c97ff81c754deb317db04fa9273841822e46ae2834dc79009d73efe84326b9a` |
| `crates/core/src/inference/native/shim.cpp` | `bb9435ea6069bf453a3b63b6caa51c0f7f08e9b416e0f3dde1f98a51b434d600` |
| `crates/core/src/models/selected/use_authority.rs` | `6a08884a0b9ef095c0ed785ef5a983858d929bb41ef775a9c1f1a7f73fa87c12` |
| `crates/core/src/models/selected/manifest/shared/quantized.rs` | `1431f4450d0605d6ab6d68687547f25dad5bfb88aff0be43a9021da0f8156c56` |
| `crates/core/src/models/selected/manifest/shared/quantized/sealed.rs` | `7412e7e8d62476dd9d186e7229febdb8b7d25dc5163cc57dc16ad38b9dc17fd0` |
| `crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs` | `c5f94426e0ce52d8495d7e62e9958def1eb24eaefa0ec13b9803d4f5c2623034` |
| `crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests/worker_tests.rs` | `776ea175a4c35a6a1899e11fad9cd20a702710e8ec93f448f4ca6a5ae4628c6c` |
| `crates/core/src/runtime/selected.rs` | `96c2eceada02ed5fdfe3bf4cd6c161c0bbfbd079f7dfb92c39a00e24d6fd1645` |
| `crates/core/src/runtime/selected/shared.rs` | `ad4a3dc276a07a68dd8d516339cbb4a7d60f1b8db9e2871144765b1eaeba9670` |
