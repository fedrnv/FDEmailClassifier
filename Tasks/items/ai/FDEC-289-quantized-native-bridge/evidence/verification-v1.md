# FDEC-289 verification

Candidate baseline: published claim `5016c3b`; FDTasks developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Changed source identities below are SHA-256 of LF-normalized bytes:

| Source | SHA-256 |
| --- | --- |
| `crates/core/src/inference/mod.rs` | `4743b4208e2749f5066ccd40902f2ceece16cbbbcd37878062211c8e1b4bf7c1` |
| `crates/core/src/inference/native.rs` | `5098e2ee4e76c27bebd0054ed838458f890ed9d4927c15bb483e4e46024124ed` |
| `crates/core/src/models/selected/manifest/shared.rs` | `9bfe88c0c93fff1ad3a3f971b502245502f5c57c5276d58f2c2a19f228c15139` |
| `crates/core/src/models/selected/manifest/shared/quantized.rs` | `76e13a90152a0d7e1c5785b50412e2d54aa26545417751c70e2ba676ab287225` |
| `crates/core/src/models/selected/tests/shared_binding_tests.rs` | `edb6f332d86702fac92ba7087c4779b8360731c3b0fea5e9345df3b5bf947447` |
| `crates/core/src/models/selected/tests/shared_binding_tests/native_bridge_tests.rs` | `c5522bc7971a1c29bf8389483763d3b214234fbb636519521046d1b183b4a9d5` |
| `crates/core/src/models/selected/tests/shared_binding_tests/quantized_tests.rs` | `88e77a85d8794ab9de592ab36fe99e5c9015373f380ac99b4453c5c8c7c07060` |
| `crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs` | `cac6db21482d7f89d35f8cfa0b0d5b2f5d4d9b3c8e0b3d26fa33effb6b20b281` |

## Result and verification

The derivative session opens only the separately checked sealed base and
profile-selected adapters, uses a derivative-specific internal one-use token,
and exclusively borrows its preparation. Both signed observations are checked
before and after native open; PID, cancellation and transactional resource
cleanup are enforced. The quantized native entry point explicitly disables all
general and security guards even if a private digest table qualifies the base.
Original F16 and derivative preparation reconstruct and compare component
identities and adapter mappings against the exact manifest bytes before use.
No production role handles or inference outputs are provided by this bridge.

On the owner-authorized Linux CPU host, commands below used offline locked
dependencies, the pinned llama.cpp checkout and Rust toolchain, a private
network namespace with `AF_ALG` only, 4 GiB memory, zero swap, and three CPU
quota. Fixtures were a random technical model, two synthetic nonzero adapters,
signed synthetic grants and invented input. No actual model or mail was used.
The Q8 technical file has SHA-256
`fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330`;
its stored GGUF tensor inspection reports five F32 and eight Q8_0 tensors.
The small file produced by the Q4_K_M technical recipe has Q5_0/Q8_0 fallback
tensors and is not evidence that a Q4_K_M native model was tested here.
All 56 LF-normalized local core and Cargo files matched the isolated VPS copy.

- `cargo test --offline --locked --release -p fdemailclassifier-core --features
  llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
  --lib shared_binding_tests -- --test-threads=1`: **11 passed, 8 ignored**;
  the eight fixture-dependent tests were then explicitly run as follows.
- Same command with `-- --ignored --test-threads=1`: **8 passed**, four each
  for original F16 and derivative Q8. Tests exercised seven role profiles,
  native adapter isolation, finite deterministic synthetic features, guard
  rejection, retained budget, both grant revocations, malformed signatures,
  CPU-only behavior, cancellation before and during open and after recheck,
  partial construction cleanup and fork of a live session. Counters do not
  instrument every allocation in the upstream native library.
- Same features and `--lib
  quantized_shared_guard_stays_disabled_even_for_private_qualified_digest`:
  **1 passed** for an otherwise security-qualified private digest.
- `cargo build --offline --locked --release -p fdemailclassifier-core
  --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch`:
  **passed without synthetic fixtures**. Windows `cargo test --offline --locked
  -p fdemailclassifier-core profiled --lib`: **3 passed**.
- Four intentional negative compiler probes in a task-owned VPS source copy
  rejected forged original preparation (E0451), forged original token (E0451),
  simultaneous mutable sessions (E0499) and transferring a session between
  threads (E0277). The modified source was restored and hash verified.
- `cargo fmt --all -- --check` and `git diff --check`: passed.

Independent session `/root/integration_gap_review` identified a private digest
guard risk and two original-selection substitution paths. The bridge now forces
the derivative guards off, protects original preparation fields, and re-derives
the original selection from signed manifest bytes. Tests reproduce descendant
base/adapter substitution and the reviewer found no further concrete bypass.
The reviewer did not execute the tests. Detailed test and negative-compiler
logs are retained in the protected task VPS workspace.

Both rechecks use caller-supplied observations: they cannot prove that the
status source or clock is trusted, that no newer revocation exists during open,
or that later output publication is fenced. Sealed snapshot budget is not full
native process RSS. A signed lineage remains an assertion, not a proof of
quantization, derivation, quality or legal rights. FDEC-287 found one invalid Q4
provider result, output differences and differing security vectors on small
synthetic samples; prior Q4 tests also changed phishing abstention to clear.
Neither Q8 nor Q4 is admitted for real mail by this task, and no FDFiles work,
CUDA, pruning, deployment or model distribution was performed.
