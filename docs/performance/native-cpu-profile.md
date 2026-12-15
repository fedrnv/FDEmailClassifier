# Native CPU performance profile

This profile exercises FDEmailClassifier's existing single-model native
CPU runtime with a fixed synthetic classification workload on a local Linux virtual
machine. The measurements describe this workload and configuration. The
fixture's random weights and small size preclude conclusions about trained
model throughput, classification quality, multilingual accuracy or phishing
reliability. GPU inference was unmeasured.

## Environment and inputs

| Input | Measured configuration |
| --- | --- |
| Product source | Published FDEC-044 claim 00db308d1bc624e64d634b9efc33d09ac0fa8eb4 and the scoped benchmark harness. |
| CPU and memory | AMD EPYC-Milan under Microsoft Hyper-V/WSL2. One socket, 4 cores, 2 threads per core, CPUs 0-7 visible and in the benchmark process affinity. Linux reported 8,128,164 KiB total RAM. The root cgroup reported unlimited CPU and memory. |
| Software | Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2, x86_64. Rust and Cargo 1.98.0, GNU C++ 13.3.0, CMake 3.28.3. |
| Build | Cargo release test profile with the repository's portable llama-cpp CPU feature, no optional AVX2, Vulkan or Q8 KV-cache variant. llama.cpp 29b52d398b294509746ec0a3f28948a3107c0213. Cargo.lock SHA-256 75a575071b7a0958244f349204c82fb2ec4d1c35ad3ae200c86c1702a9fb6182. |
| Technical model | Previously admitted FDEC-022 fixture. GGUF v3, 125,024 bytes, seed 253. All 12 tensors are F32 (unquantized). Single Llama transformer layer, embedding width 32, 296 synthetic tokens and training context metadata 512. SHA-256 88fe1b7d26a3938d624bcdc3ef652541b1559ce75741a64f53c24ea0a92ec604. |
| Runtime | CPU selected explicitly and confirmed by the runtime. Two configured CPU threads, queue capacity one, configured context 2,048, and one classification attempt. The classifier bounds generation to 512 new tokens per attempt. The emitted token count was unmeasured. |
| Workload | Fixed in-memory synthetic fields from the existing runtime test, five warmup requests, then 50 serial submit-and-wait requests per process. |

The fixture origin and the pinned native source are recorded in the
[FDEC-022 software verification](../../Tasks/items/foundation/FDEC-022-local-gguf-backend/evidence/software-acceptance-verification-v2.md).
The native checkout's MIT license hash is
94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d.
The benchmark publishes source and aggregate measurements.

## Measurement method

The harness starts the native worker once. Startup latency measures from
before worker creation through model initialization and readiness. It
excludes the fixture integrity check. Warmed request latency includes
constructing the synthetic input, queue submission and waiting for the
advisory result, which may abstain. The median averages the two middle observations and p95 uses
the nearest rank. Throughput divides 50 completed requests by the elapsed
monotonic duration of the entire measured loop. Linux VmHWM is process peak
resident memory through the workload, including the test runner, loaded model,
runtime and allocated context. RSS covers the process and includes no
compilation or other processes.

## CPU results

All three fresh processes completed 50 measured advisory calls after five
warmups. The operating system's file cache was left in its normal state.

| Executable | Startup (ms) | Min (ms) | Median (ms) | p95 (ms) | Max (ms) | Loop (s) | Requests/s | Peak RSS (KiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Initial executable, run 1 | 12.42 | 3390.32 | 5429.35 | 6486.87 | 6599.08 | 265.975 | 0.188 | 17,960 |
| Initial executable, run 2 | 19.80 | 1931.67 | 3542.80 | 5484.61 | 6032.06 | 181.866 | 0.275 | 17,708 |
| Final executable | 40.28 | 1554.79 | 2685.24 | 4383.49 | 4738.39 | 140.691 | 0.355 | 17,596 |

The first two raw JSON results mislabeled the attempt count as a token cap.
The final executable corrected the metadata and ran the same request settings.
Its result SHA-256 was
22459fb0c1f635924e0a8bda5c230e6d3e33bcb1f535ffb299fae1df2f8c4c0d.
The timing spread above records observed wall-clock variation on this virtual
machine. The [verification record](../../Tasks/items/quality/FDEC-044-performance-profile/evidence/local-verification-v1.md)
binds the exact harnesses, result hashes and rejection checks.

## Reproduce

Use a disposable Linux checkout and an offline Cargo cache containing the
exact locked packages. Set FDEC_LLAMA_CPP_DIR to the clean pinned llama.cpp
checkout. Set TECHNICAL_GGUF to the previously admitted, immutable local
fixture. The benchmark hashes it before creating the runtime. The commands
temporarily include the scoped harness in the product's existing private CPU
test module, which owns the technical model admission boundary.

    export FDEC_LLAMA_CPP_DIR=/local/verified/llama.cpp
    export TECHNICAL_GGUF=/local/verified/technical.gguf
    export CARGO_TARGET_DIR=/local/new/fdec044-target
    export CARGO_BUILD_JOBS=4
    printf '\ninclude!("../../../../benchmarks/cpu-profile.rs");\n' \
      >> crates/core/src/runtime/tests.rs
    cargo test --locked --offline --release -p fdemailclassifier-core \
      --features llama-cpp --lib --no-run

Set TEST_BINARY to the exact executable printed by Cargo. The result requires
a new path in an existing writable directory on a filesystem supporting
hard links. The runner stages the completed JSON beside the destination and
publishes it only after the test succeeds.

    bash benchmarks/run-cpu-profile.sh \
      "$TEST_BINARY" "$TECHNICAL_GGUF" ./cpu-profile.json

To exercise rejection, create a same-size invalid fixture in the disposable
workspace and rerun against the existing result destination. Expect a nonzero
exit, an explicit fixture digest error and an identical result digest.
Cargo clean removes the separately configured target. Restore the temporary
test-module include in the disposable checkout after running the benchmark.

    truncate -s 125024 ./invalid.gguf
    sha256sum ./cpu-profile.json
    bash benchmarks/run-cpu-profile.sh \
      "$TEST_BINARY" ./invalid.gguf ./cpu-profile.json
    sha256sum ./cpu-profile.json
