# FDEC-022 Vulkan backend verification

Candidate base: `1cb629064d337365383438b7ebafc6cc2966e72d`. The final
implementation diff against that base had SHA-256
`13b99ba0cd4ef9c23eeed6b232ae492471fa3f02b8b110ed46ab292e851b51e7`
on both the Windows workstation and the separate Linux test checkout. The
backend remains pinned to llama.cpp
`29b52d398b294509746ec0a3f28948a3107c0213` and its MIT license as recorded in
`runtime-source-audit-v1.md`.

The opt-in `llama-vulkan` Cargo feature enables Vulkan on Linux, requests all
model layers on the selected backend, and observes an explicit CPU-fallback
option. The CPU feature remains the default native implementation. CMake cache
inspection confirmed `GGML_VULKAN=ON`, `GGML_CUDA=OFF`, `GGML_RPC=OFF`,
`GGML_METAL=OFF` and `GGML_BACKEND_DL=OFF` for the tested Vulkan build.

Linux local tests ran on the owner-authorized VPS, Ubuntu 26.04.1 x86-64,
Rust 1.98.0, GCC 15.2, CMake 4.2.3, glslc 2026.1, Vulkan development loader
1.4.341, SPIR-V headers 1.4.341 and Mesa lavapipe 26.0.8. The only model was
the random-weight technical GGUF, SHA-256
`734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.
With `FDEC_LLAMA_CPP_DIR` and `FDEC_TEST_GGUF` set to the private local fixture
paths and `VK_DRIVER_FILES` set to the Mesa lavapipe ICD:

| Check | Result |
| --- | --- |
| `GGML_VK_VISIBLE_DEVICES=0 cargo test --locked -p fdemailclassifier-core --features llama-vulkan vulkan_load_and_generate_on_technical_model -- --ignored` | PASS: explicit software Vulkan selection, model load, tokenization and repeated deterministic generation |
| Without `GGML_VK_VISIBLE_DEVICES`: `cargo test --locked -p fdemailclassifier-core --features llama-vulkan unavailable_vulkan_requires_explicit_cpu_fallback -- --ignored` | PASS: unavailable GPU rejects by default; explicitly permitted fallback loads and generates on CPU |
| `cargo test --locked -p fdemailclassifier-core --features llama-vulkan` | PASS: 11 unit tests and 2 documentation tests; three fixture-dependent checks are separately ignored |
| `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-vulkan -- -D warnings` | PASS |

The first Vulkan fixture invocation omitted `GGML_VK_VISIBLE_DEVICES=0` and
correctly reported `UnsupportedDevice`: upstream ignores software Vulkan devices
by default. The explicit test selection above passed. It is a software test and
does not establish physical GPU compatibility, speed or model quality.

On Windows x86-64, Rust 1.98.0 and MSVC 19.44.35230, the default core tests
passed (11 unit and 2 documentation tests). The `llama-cpp` inference tests
passed (4; the fixture test run separately) and the explicitly invoked technical
fixture test passed CPU load, tokenization, deterministic generation and model
file lease lifetime. Clippy with `--features llama-cpp --all-targets -- -D
warnings`, `cargo fmt --all -- --check` and `git diff --check` passed.

No CUDA check, real email, trained weight or package distribution was performed.
The Vulkan loader and shader tooling are system development dependencies; their
own distribution and license inventory must be reviewed before packaging. The
model registry, real-model admission and FDFiles integration are separate work;
this evidence does not approve any of them or a product release.
