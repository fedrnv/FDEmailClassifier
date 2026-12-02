# FDEC-022 pinned CPU backend source audit

Before compilation, the upstream `ggml-org/llama.cpp` source was fetched at
commit `29b52d398b294509746ec0a3f28948a3107c0213` into a separate local
checkout. Its HEAD matches the pinned revision in `models/export-runtime-v1.json`
and `git status --short` reported no modifications or untracked files. The
root MIT `LICENSE` is 1,078 bytes with SHA-256
`94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d`, matching
that recorded profile. Copyright and license notices must accompany any later
redistribution; this audit authorizes local development, not release packaging.

The proposed build links the upstream `llama`, `ggml`, `ggml-base` and CPU
backend targets, together with the local project adapter and standard platform
threading/C++ runtimes. CMake configuration disables upstream common utilities,
tools, examples, tests, network, GPU backends, OpenMP and dynamic backend
discovery. The portable x86 baseline also disables optional SSE4.2, AVX,
AVX2, FMA, F16C, BMI2 and CPU repacking instead of relying on host-specific
instructions. The upstream root CMake declares vendor interface directories;
the selected core and CPU source trees do not include their headers. The local
configured build produced only `fdec_native`, `llama`, `ggml`, `ggml-cpu` and
`ggml-base` static libraries. Windows additionally links the operating system's
`advapi32` for CPU-device inspection. A later packaged distribution must
inventory its own complete build, toolchain and runtime dependencies.

No model weights, email corpus or pretrained data are included or approved by
this audit. GPU support and model publication remain outside the verified CPU
baseline.
