# FDEC-022 native backend software verification

The existing Codex claim resumed at published source 3a6d932412317c993d615badd34528dd5d7467fc after
D003 closure at 23d3ee1c5f0633a6b1b2c923eb63b18f784ad7d6. The D004
owner decision is bound at Tasks/epics/FDEC-EPIC-D004/evidence/software-acceptance-scope-v1.json, SHA-256 51e565915ccdf1515534bc5b78c9e3cdfa0b31c2de0344f84f6ef1311351cefb.
The prospective task-local amendment and readied AC matrix are bound in
evidence/readiness-resume-v2.json, SHA-256 c19527b87e6baea48cf99c8aba07a0804d5bd0bb7bdaeaa3783d66ba14a1c0ea, under manual
FDTasks 5.13 policy SHA-256 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a. Native mechanical qualification
remains 5.6. The tested tree is 299052773072c83d34fa66facb2d8f95f40fd0ca and its core crate tree is ab29df89d2dcae49b556fda9afb76f10b565b512.
This turn verified the published implementation and made no product source
changes. D004's targeted integration gate and independent review remain open.

| Criterion | Local command | Actual result |
| --- | --- | --- |
| AC-01, AC-02 | cargo test --locked --offline -p fdemailclassifier-core --lib inference::tests:: | Windows x86-64 MSVC, 3 passed. Disabled backend, resource limits and unavailable accelerator behavior. |
| AC-01, AC-02 | cargo test --locked --offline -p fdemailclassifier-core --features llama-cpp --lib inference::tests:: | Linux x86-64 CPU, 3 passed and 7 fixture-dependent tests ignored in this invocation. Missing, malformed and mismatched local inputs rejected. |
| AC-01, AC-02 | cargo test --locked --offline -p fdemailclassifier-core --features llama-cpp --lib inference::tests::cpu_load -- --ignored | Linux x86-64 CPU, 2 passed. Direct and sealed technical model loads, deterministic tokenization and generation, output and context bounds, cancellation, recovery after rejection, and retained and released sealed descriptor. |

The CPU fixture was generated locally with Python's standard library,
seed 253 and a synthetic vocabulary. The 125,024-byte GGUF and its reusable
reference matched SHA-256
88fe1b7d26a3938d624bcdc3ef652541b1559ce75741a64f53c24ea0a92ec604.
Generator SHA-256 was 44d5f55f33d7a75241344458a83f5f63b1525be844e2df45ab662875e1b3981a.
The clean local upstream checkout was pinned to
29b52d398b294509746ec0a3f28948a3107c0213 and the MIT license SHA-256 was
94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d.
Both platforms used Rust and Cargo 1.98.0. Linux used local Ubuntu 24.04 WSL2,
GCC 13.3.0, CMake 3.28.3 and offline lockfile-vendored crates. Git archive
SHA-256 was 6fd065ee78c60c93107a39df949e45fc1b540919658ccc9a32ffd194538db621.

Inspection confirmed the opt-in Cargo Vulkan feature, Linux-only build gate,
CMake device toggles and explicit CPU fallback. The current native build used
portable CPU, with CUDA, Vulkan and optional AVX2 disabled. The historical
Windows protected-handle and Linux Vulkan observations remain tied to their
original source and fixture identities. This run used no CUDA, physical GPU,
production weights, real mail, admission authority or release operation.

Windows assertion output SHA-256 was
cc4f9444c6bb6f71505aebd5e94925395432b22aff50cf2330606870eeb8b796
and build output SHA-256 was
0a2f4e518e879cf494b877a045b872a6fb7792a1a01b9d28478a3fe70aa58ab1.
Test assertions completed. The capture wrapper was stopped after Cargo and
the test runner exited because the wrapper did not return. Both Linux test commands exited zero.
Linux focused output SHA-256 was 1eed6e8303104a87a9fda0f0931f23f6883ce0170a80e0d3392754d6a3d46255.
Linux technical-model output SHA-256 was c3f23d397e7651b0f067ac73a3bc38b380abdd1a9f3933e07d52784d800dc4e1.

Keep the existing reusable toolchain, vendored cache, verified upstream checkout
and technical fixture. Retain the exact source extraction and Cargo/CMake
cache at /root/.fdec022-owned.hXKu8njL/source and its target subdirectory for
unchanged native inputs. CMake binds absolute source paths. Dispose of the
transient archives, duplicate fixture and captures after publication readback.
Previously denied paths remain outside that cleanup.
