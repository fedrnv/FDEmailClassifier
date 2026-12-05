# FDEC-275 verification: opt-in x86-64 CPU acceleration

Candidate base: `d06c297` on 2026-12-05; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The following are SHA-256 identities of changed files after LF normalization:

| File | SHA-256 |
| --- | --- |
| `bindings/python/Cargo.toml` | `9cbfa3ea6d073dfc7d6dbe514502f4581ebfbec7c6264a28e868a0070d5f065d` |
| `crates/core/Cargo.toml` | `1786a73778c6d00dd0046b29058b4ef3683ac2ef6391361d0a9fadab10498446` |
| `crates/core/build.rs` | `d288633bb916a1c4daa6bdb0f63042f0819deb74dd7fba586bb5b5052efc2a07` |
| `crates/core/src/inference/README.md` | `039fa31b76e2a7e05a82c95630e9299c50d0ea1b6ba2489c68b6f131eef9cb68` |
| `crates/core/src/inference/native.rs` | `0837234f21a66bdeb4cd36f573f1758d66d0c261f4304a28aff81e085fde3609` |
| `crates/core/src/inference/native/CMakeLists.txt` | `74001b55bafbb6c9cabde92d3c4b220d3c1142b5e7036fb3727d045b5b63e33c` |

The new `llama-cpp-avx2` core feature and `native-cpu-avx2` Python feature
select a separate Linux x86-64 build. Its pinned backend requires SSE4.2, AVX,
AVX2, FMA, F16C and BMI2. The normal `llama-cpp` and `native-cpu` options
remain the generic backend. Rust checks the required CPU/OS features before
model opening and before native GPU availability queries; without support it
fails closed. Subsequent native operations require a successfully opened model.
This does not automatically switch artifacts or change model identity, token,
rights or consent checks.

Focused local evidence:

- On Windows, `cargo test --locked -p fdemailclassifier-core inference`
  passed 5 tests with the default disabled-native backend. `cargo check --locked
  -p fdemailclassifier-core --features llama-cpp-avx2` failed as intended before
  native configuration because the target was Windows. Invoking that build
  script with a simulated Linux `aarch64` target also rejected the option.
- On the authorized Linux x86-64 VPS, Rust 1.98, GCC 15.2 and CMake 4.2 built
  both `cargo test --offline --locked -p fdemailclassifier-core --features
  llama-cpp -j2 --no-run` and the same command with `llama-cpp-avx2`. Cache
  and compiler-command inspection showed no optional x86 ISA flags in the
  baseline, and exactly `-msse4.2 -mf16c -mfma -mbmi2 -mavx -mavx2` in the
  accelerated CPU source. CUDA, OpenMP, CPU repacking and AVX-512 remained off.
  Disassembly of the accelerated CPU library confirmed vector instructions.
  Native source-tree verification in the existing build script ran before and
  after each CMake build.
- The baseline inference test filter passed 6 tests, with 5 explicitly ignored
  fixture tests; the accelerated filter passed 7 with 6 ignored. The ignored
  technical-model generation, sealed Linux descriptor and selected-token guard
  tests were each run separately with both builds and passed. Their only model
  was the local random technical GGUF, SHA-256
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
  it contains no trained weights or real mail.
- QEMU user-mode 10.2.1 executed the accelerated test binary on `Nehalem`
  without AVX and on `Haswell` with each of `sse4.2`, `avx`, `avx2`, `fma`,
  `f16c`, `bmi2` and `xsave` individually masked. The process started and
  `inference::native::acceleration_tests::accelerated_build_rejects_unsupported_host_before_native_calls`
  passed for each relevant case. The seven masked-feature cases passed again
  using an optimized Rust release test binary. The generic binary loaded and
  generated on the same technical model under emulated `Nehalem`.
- The Python binding built offline with `--features native-cpu-avx2` in debug
  and `--release` profiles. Both imported on the VPS and under emulated
  `Nehalem` without exposing synthetic exports. The release Python import
  verifies process/module initialization; the incompatible-host model-open
  and GPU-query guards were exercised in the separately compiled Rust tests.
- The combined `llama-cpp-avx2,llama-vulkan` native test binary compiled, and
  its unsupported-CPU guard passed under emulation. The existing Vulkan
  technical-model test initially failed with `UnsupportedDevice` when the
  only Vulkan device was software lavapipe: the pinned backend excludes CPU
  devices by default. A separate Vulkan loader check found one CPU device;
  after explicitly setting `GGML_VK_VISIBLE_DEVICES=0` the technical-model
  test passed. The separate default-device test confirmed an unavailable
  Vulkan request needs explicit CPU fallback. This tests software Vulkan only,
  not a physical GPU; no CUDA backend or CUDA test was used.
- `rustfmt --edition 2024 --check` on the two changed Rust files and
  `git diff --check` passed. All six candidate source files were compared by
  normalized hash against the tested VPS copy. The task-owned temporary
  transfer archive and patch on Windows were removed; the private build and
  emulator evidence remain on the authorized VPS for review.

Linux build and tests ran offline in bounded systemd units with private network,
zero swap, and at most two CPUs; the original failure and changed Vulkan test
environment are retained in the unit journal. QEMU masks are an emulation, not
proof for every real processor or hypervisor. The accelerated artifact assumes
uniform compatible features on all CPUs available to its process and ordinary
portable compiler flags; custom higher ISA targets require separate
qualification. No controlled latency benchmark was run on trained weights,
and the FDEC-274 diagnostic used a different accelerated configuration. These
tests do not establish model accuracy, real-mail permission or release readiness.
