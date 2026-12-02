# FDEC-022 CPU backend progress

Candidate base: `7393417`; FDTasks 5.7 policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The CPU source is the clean pinned llama.cpp revision and MIT license recorded
in `runtime-source-audit-v1.md`. Windows x86-64 used Rust/Cargo 1.98.0,
MSVC 19.44.35230 and CMake 3.31.6-msvc6. The CMake cache confirmed that GPU,
network, OpenMP, dynamic backend discovery and optional x86 SSE4.2/AVX/AVX2/
BMI2 paths were disabled. This proves configuration on this host, not execution
on older CPUs or another operating system.

The local technical fixture was generated from deterministic random Qwen3
weights and the previously hash-verified tokenizer, without pretrained tensors,
emails, labels or network access. Its 15,676,512-byte GGUF has SHA-256
`734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6` before
and after the native tests. It is not a trained classifier or quality evidence.

| Check | Result |
| --- | --- |
| `cargo fmt --all -- --check` | PASS |
| `cargo test --locked -p fdemailclassifier-core` | PASS, 9 unit tests and 1 compile-fail thread-boundary doc test |
| `cargo test --locked -p fdemailclassifier-core --features llama-cpp inference` | PASS, 2 tests; the separately invoked fixture test is marked ignored in this command |
| `cargo test --locked -p fdemailclassifier-core --features llama-cpp cpu_load_tokenize_and_generate_deterministically_on_technical_model -- --ignored` | PASS, 1 actual local CPU model load, tokenization and repeated greedy generation; invalid input and context limits are rejected and a subsequent call still works |
| `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings` | PASS |
| `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-cpp -- -D warnings` | PASS |

For native commands, `FDEC_LLAMA_CPP_DIR` identified the clean pinned checkout;
`FDEC_TEST_GGUF` identified the technical fixture for the explicit ignored
test. The Visual Studio CMake directory was placed on `PATH`. Missing and
malformed models, bounded configuration, explicit GPU failure and explicit
CPU fallback were checked without echoing paths. The first native build failed
on a Windows verbatim path; the corrected build then exposed a missing
`advapi32` link dependency. Both were corrected before the passing runs.

The CPU adapter is opt-in. It exposes bounded tokenization and greedy
generation through a narrow owned native boundary; it does not admit model
packages, verify their use rights, map classifications or perform mailbox
actions. The caller must enforce those separate controls. GPU is unsupported;
no CUDA test or capability claim is made. FDEC-022 remains In Progress pending
the remaining accepted scope and integration with model admission. No real
email, trained model inference, public model publication, FDFiles activation or
release occurred.

The SHA-256 of compact JSON mapping the nine candidate code/documentation paths
to the SHA-256 of their staged Git blob bytes, sorted by path with no JSON
whitespace, is `7261c0fa6cbdc1ab2a9218d3f273f5fe3cdbd64b5978dea97d544048db45a9e1`.
