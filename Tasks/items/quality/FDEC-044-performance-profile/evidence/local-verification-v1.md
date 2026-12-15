# FDEC-044 native CPU performance verification

The published claim 00db308d1bc624e64d634b9efc33d09ac0fa8eb4 supplied the
product source. The tested implementation files and staged candidate tree
are bound by the adjacent closure proof. The adopted manual FDTasks 5.13
policy SHA-256 is
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
The pinned native qualification is 5.6.

## AC-01. Real CPU measurements

- Windows Administrator was verified for development. Execution was local
  Ubuntu 24.04.5 LTS on the x86-64 WSL2 host, AMD EPYC-Milan guest topology
  with four cores, eight logical CPUs and affinity 0-7. Rust and Cargo
  1.98.0, GNU C++ 13.3.0 and CMake 3.28.3 built the portable release target.
- The initial offline resolution attempt using the older WSL vendor cache
  stopped with Cargo exit 101 because it offered serde 1.0.229 in place of
  locked 1.0.230. It did not run compilation or tests. The corrected command
  used the shared Cargo cache containing the exact accepted archives and
  an owned ext4 target. The fresh optimized build completed in 23m 48s.
  A scoped rebuild after the output metadata correction completed in
  2m 35s. Both builds reported the same two optional model warnings.
- The exact build command was
  `cargo test --locked --offline --release -p fdemailclassifier-core --features llama-cpp --lib --no-run`.
  A temporary include in the existing private runtime test module bound
  the CPU harness. CMake configuration was Release, portable x86-64, with
  AVX2, Vulkan and optional Q8 KV cache disabled. Verified llama.cpp
  revision was 29b52d398b294509746ec0a3f28948a3107c0213.
- The admitted technical fixture had 125,024 bytes with all 12 tensors F32
  and digest 88fe1b7d26a3938d624bcdc3ef652541b1559ce75741a64f53c24ea0a92ec604.
  Its retained synthetic generator SHA-256 was
  44d5f55f33d7a75241344458a83f5f63b1525be844e2df45ab662875e1b3981a.
- `bash benchmarks/run-cpu-profile.sh "$TEST_BINARY" "$TECHNICAL_GGUF" "$RESULT"`
  completed three fresh-process observations. Each processed five warmups
  and 50 measured advisory calls with one classification attempt each.
  The product's per-attempt limit is 512 new tokens, and actual emitted
  token counts were unmeasured. The
  [performance report](../../../../../docs/performance/native-cpu-profile.md)
  records the measured values and methods. GPU was unmeasured.
- The first two completed tests used harness SHA-256
  0a51b6bbd78192673d70aee682e909c59b0c0975cb77e93cc6b53a925f03bf55
  and executable SHA-256
  ede279d650fb172713ae82f7b631f2adf0b85a5b3b76653e09bbc2c1fdb6057e.
  Their raw results had SHA-256
  6c0904ad8915ab08c93eb7f6d77e036ec2b4462bb18b5dfe9e4473a431f79c5c
  and 734ac27331b601025f12ef11821c7d8fdcf83a1d3f3d03f27b14d7a6ed321406,
  respectively. Those records mislabeled the attempt count as
  `generated_token_cap`. After both exact workers exited, the optional
  repeat supervisor was deliberately ended at the boundary, before its
  next worker could start. The final harness binds the reported attempt
  count and the request setting to the same constant. This correction
  preserved the actual setting and left the prior measurements and raw
  result digests unchanged.
- The final optimized executable SHA-256 was
  7f9d24b8ffe4764189fc2dc1e7e8b143fa8f02b12f903bbb57ebeb99ac65ceea.
  The verified final harness, wrapper, and temporary include file had
  SHA-256 ce7a3c7ef37a013dc893224387775e37cbb16625d15be47b306d749d1643bcec,
  089a4ed5d25d53a18cf76ad14355801896fbe00e772cc2bcb25f2847d4b22149,
  and 3cb12d4c28f69704e6e23799126fa7c7172ec52f56952bfe102bf2ede3aa99de.

- The final result carried `classification_attempts: 1` and SHA-256
  22459fb0c1f635924e0a8bda5c230e6d3e33bcb1f535ffb299fae1df2f8c4c0d.
  It completed 50 calls in 140.690993399 seconds, 0.35538877643858746
  requests per second, with peak process RSS 17,596 KiB. Median request
  latency was 2,685.240748 ms and p95 was 4,383.491743 ms.

## AC-02. Invalid fixture and result preservation

A fresh sparse all-zero file was sized to 125,024 bytes using
`truncate -s 125024 "$INVALID_GGUF"`. Running the exact benchmark via
`bash benchmarks/run-cpu-profile.sh "$TEST_BINARY" "$INVALID_GGUF" "$RESULT"`
against the existing final result exited 1 in 0.01 seconds with an explicit
technical fixture SHA-256 mismatch before loading the native runtime.
Standard output was empty. SHA-256 checks before and after the rejection
matched the final result digest above. The initial executable also passed
this rejection check with its first result unchanged.

## Scope and cleanup

The actor inspected the scoped runner, Rust harness and measured report.
`bash -n benchmarks/run-cpu-profile.sh` and
`rustfmt --check --edition 2024 benchmarks/cpu-profile.rs` passed. The
staged record and source are checked with `git diff --cached --check` and
the production `powershell -NoProfile -File scripts/validate_tasks/repository.ps1`
entry point. The first draft request also listed its own closure proof as a verification entry, and the validator rejected that circular reference. The corrected request references the verification evidence bound by the proof. D007 integration and independent review are separate tasks.

`cargo clean --offline --target-dir "$CARGO_TARGET_DIR"` removed 954 files
and 176.5 MiB from the owned WSL build target. The target, exact scratch
result and rejection files, and owned empty directory were removed and
verified absent. The temporary source include was restored and its tracked
hash revalidated. Normal detached worktree removal follows published
closure readback. The pinned reusable fixture, upstream source and shared
Cargo cache were retained.
