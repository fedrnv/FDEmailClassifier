# Python shared quantized host: software checkpoint

FDEC-032 remains InProgress under the owner's software-only D005 overlap;
this evidence is not task or Epic closure. The implementation uses the
existing FDEC-312 Linux 64-bit Rust host, behind the new opt-in Python build
feature `native-cpu-shared-lora`. It provides explicit original and derivative
use inputs, seven nonempty role subsets, fixed or adaptive CPU context, bounded
startup/request settings, cancellable requests, exact-input receipt binding,
same-worker recheck and a separate high-level Python wrapper. Existing Python
API defaults remain unchanged; ordinary builds reject the new preparation
entry when the feature is absent.

The host updates both observations explicitly. The Rust-owned source advances
the trusted host's initial UTC conservatively using Linux boot time, rejects
rollback, conflicts and malformed/partial updates, and maintains a process-local
authenticated status high-water mark. It does not discover revocations or
provide durable rollback protection, externally trusted time, a publication
fence, or a guarantee about external time while an entire VM is paused. The
time bound can expire early. The caller retains all of those responsibilities.

## Verification

Published baseline was `851dbd8`; the Linux build used its source archive and
the directly changed source/test overlays. Changed source hashes below are
SHA-256 of UTF-8 bytes with CRLF normalized to LF; these bind public code only.
The VPS used Rust 1.98, pinned llama.cpp, CPython 3.13, offline Cargo and
network-isolated CPU units, with zero swap and bounded memory/CPU/time. The
technical extension included a private, test-only guard list for the existing
random Q5 and synthetic adapters. No trained weights, actual mail, CUDA,
pruning, deployment or redistribution was used.

- Linux shared-feature Rust tests: 8 passed, covering clock arithmetic,
  rollback, partial updates, authenticated status conflicts and recovery.
  A standalone Windows clock harness passed 5 tests. An intermediate clock
  assertion incorrectly expected overflow after arithmetic was widened to
  `u128`; the assertion was corrected and the affected tests passed.
- Linux Python shared-feature compatibility and boundary tests: 29 run,
  7 skipped; ordinary default build: 29 run, 9 skipped. Skips are feature-
  or technical-fixture-specific and are not represented as passes.
- Separately isolated technical Q5 tests started all seven role profiles,
  alternating fixed and adaptive contexts. The security-only profile ran a
  synthetic input through Python to the worker, exact-input bound result and
  same-worker recheck. Invalid numeric arguments, rollback, fail-closed update
  and recovery were exercised. An independent fork test rejected inherited
  session use and verified that the parent remained usable. These use random
  technical weights and test authority, not the selected trained classifier.
- Windows ordinary `cargo check --locked --offline --manifest-path
  bindings/python/Cargo.toml` passed. Linux shared-feature build and Clippy
  with `-D warnings` passed; `cargo fmt --check` and `git diff --check` passed.
  The first Linux archive omitted a required tracked prompt file; the file was
  added before the successful build. Initial Clippy invocation lacked the pinned
  rustup environment; the corrected invocation found two equivalent nested
  `if` style warnings, which were fixed and rechecked. The final Rust source
  differs from the technical-run source only in those two equivalent `Drop`
  condition spellings; tests were not repeated solely for that style change.
- A separate agent reviewed the design and final diff, identifying stale-time,
  partial-status, mismatched-pair and accumulating-rounding hazards. Each was
  corrected and checked. The reviewer did not independently rerun the tests.

The public code inputs were:

| Path under `bindings/python` | SHA-256 |
| --- | --- |
| `Cargo.toml` | `2e5a78bc408f49839b958a12942dddf19963503ba796bff698831eac19312f54` |
| `README.md` | `1f82ecb8869831a5f8b12bbd4a8edd32eb4abd1d84056a01701910708ceb981c` |
| `src/candidate.rs` | `397c4a458a9ffb694c056cf05c2864fca1f811c1882431693452fc1bc8ce5270` |
| `src/lib.rs` | `056b5bcb0f2496c4cd356f1e69538ac7ea6ef031c7757475511bf7271732bbae` |
| `src/quantized.rs` | `094ddaee12059bf56a16d89938d28258a621c04f675914d5625859e1b736147f` |
| `src/quantized_clock.rs` | `089a9a842e25b82c9a06c21561d68966a54acac369a8bd5769005c4e2e36d40e` |
| `python/fdemailclassifier/__init__.py` | `52389799544431cc4defea53cf558ee023260956ace5c0c0dde407443e9e77fe` |
| `python/fdemailclassifier/_native.pyi` | `dc93ff42e8de26b3fde8f127e43ea9d44eef1312064f40c639805536896c31bb` |
| `tests/quantized_clock_harness.rs` | `b6e8db22c4ddf63f733fed403e82241f0c219ac2a9d9a5aff0ce8266f71cc967` |
| `tests/test_quantized.py` | `0c99dcd1260a193f35564ebfbfbc79b68fc1da97eb2213371690317fdc5f7f82` |

The technical checks establish neither general-provider classification quality
nor selected-model admission, production capacity, current rights or FDFiles
integration. The selected model's production native tuple guard is still
closed by default. The `maturin` command was not available on the current
Windows PATH; these new extension builds are not wheel verification. A fresh
wheel and its install tests remain necessary for FDEC-032. Keep earlier private
proofs and denied cleanup targets.
