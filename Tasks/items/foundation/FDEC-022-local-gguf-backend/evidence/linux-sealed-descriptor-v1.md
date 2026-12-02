# FDEC-022 Linux sealed descriptor handoff

Candidate base: `513af051f3b3e7e4348e96ca86daa9f80928f9ac`. The Linux test
source `crates/core/src/inference/tests.rs` had SHA-256
`4bc645f7fa4f9f264dbd0734882a937ed3f726c088537f4c35f290e46895139c`
on both the Windows workstation and the owner-authorized Linux test host.
The locally generated random-weight GGUF had SHA-256
`734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.
The pinned llama.cpp revision remains
`29b52d398b294509746ec0a3f28948a3107c0213`.

On Ubuntu 26.04.1 x86-64, Rust 1.98.0 and GCC 15.2, with
`FDEC_LLAMA_CPP_DIR` and `FDEC_TEST_GGUF` set to the local source and random
fixture, the following passed:

```text
cargo test --locked -p fdemailclassifier-core --features llama-cpp cpu_loads_a_sealed_linux_file_descriptor -- --ignored
cargo test --locked -p fdemailclassifier-core --features llama-cpp inference
cargo test --locked -p fdemailclassifier-core --features llama-vulkan cpu_loads_a_sealed_linux_file_descriptor -- --ignored
cargo test --locked -p fdemailclassifier-core --features llama-vulkan
cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-vulkan -- -D warnings
```

The dedicated test copies only the synthetic model into an anonymous Linux
`memfd`, applies and reads back write, grow, shrink and seal seals, confirms a
write to existing bytes is rejected, and loads it through `/proc/self/fd` on
CPU. Tokenization and deterministic generation passed. A weak reference showed
that the native model retains the descriptor after the admission token is
dropped and releases it after model destruction. The original fixture was not
modified. Windows default core tests, documentation tests, formatting and
`git diff --check` also passed. No CUDA check or physical GPU is involved.

This qualifies only the backend's synthetic sealed-descriptor handoff. The
future registry must separately verify model identity, rights, compatibility,
resource limits and safe creation and sealing before it issues a production
token. No real model has been admitted and no real mail was used.

After FDEC-252, the local repository projection reports FDEC-022 InProgress,
D004 Active and its D003 prerequisite Active. The current native admission
implementation requires every parent dependency to be Done for closure. The
owner's explicit exception permits parallel software implementation, while
D004 closure, real-model checks and release remain dependent on their existing
gates. Accordingly this is not a claim that FDEC-022 was closed. Next software
work is the separately scoped FDEC-025 registry using synthetic data; resume
FDEC-022's formal closure once its applicable prerequisites are met.
