# FDEC-306 internal signed Q5 candidate

## Result and boundary

The internal shared-candidate parser now accepts the exact signed lineage label
`Q5_K_M` as well as the existing Q8 and Q4 labels. It still authenticates the
original manifest and separately signed derivative record, exact file identities
and sizes, role profile, status and installation scope. The new label does not
inspect a GGUF's tensor types and does not add a private tuple, native guard,
public API, derivative result identity, trust root or production-use grant.
F16, Q8 and Q4 defaults and authorization rules are unchanged.

FDEC-295 observed a 525.8 MiB Q5 derivative versus 767.5 MiB for Q8, with a
private test-only overlay. Those measurements and this change do not establish
model quality, positive security detection, current rights or service capacity.
Earlier Q8 and Q4 security-decision differences and positive-example
abstentions remain unresolved. No trained weights, real mail, private tuple,
pruning, CUDA, FDFiles integration or deployment were used in this task.

## Checks

The Linux CPU VPS used Rust 1.98.0, offline locked dependencies and pinned
llama.cpp `29b52d398b294509746ec0a3f28948a3107c0213`. The retained unit
`fdec306-q5-test` used a 9 GiB memory maximum, zero swap, at most two CPUs,
128 tasks, private networking, restricted socket families, no core dumps and
the task's [run-linux.sh](../scripts/run-linux.sh). It completed with systemd
`Result=success`, `ExecMainCode=1`, `ExecMainStatus=0`; systemd reported peak
memory 1,180,557,312 bytes and swap peak zero. The exited unit's cgroup was
already removed when inspected, so individual memory-event counters were not
available and are not claimed. Detailed streams remain on the VPS.

| AC | Check | Result |
| --- | --- | --- |
| AC-01, AC-02 | `cargo test --offline --locked --release -p fdemailclassifier-core --no-default-features --lib shared_binding_tests::quantized_tests -- --test-threads=1` | PASS: five tests. Q5 joins Q8/Q4 across all seven profiles, exact snapshots and quota release, signed identity/format mutations, stale grants and revocations. Relabelling with the old derivative grant fails. |
| AC-02 | Same Linux runner with shared-LoRA, AVX2, small-ubatch and synthetic features; ignored `q5_shared_roles_open_but_deny_unqualified_operations` | PASS: one test opens all seven technical profiles with synthetic signatures, confirms role masks, rejects unqualified general and security guards and checks no native generation or leaked ownership. No private allowlist was supplied. |
| AC-03 | Same features, ignored `bound_shared_roles_guard_inputs_and_invalidate_failed_observations` and `verified_native_bridge_opens_all_profiles_and_retains_budget` | PASS: one Q8 and one F16 native compatibility test. |
| AC-03 | `cargo build --offline --locked --release -p fdemailclassifier-core --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch --lib` | PASS: normal Linux build without synthetic fixtures. CMake configuration confirmed test counters OFF, shared LoRA and small microbatch ON, CUDA/Metal/Vulkan OFF. |
| Static | `cargo fmt --all -- --check`; `git diff --check` | PASS. A Windows no-default-features test invocation compiled but selected zero Linux-only tests; it is not counted as behavioral evidence. |

The technical Q5-labelled fixture was created from a random model in FDEC-295;
its small dimensions caused fallback quantization and it contains no Q5_K
tensors. This native guard test therefore does not qualify Q5_K kernels.
Signed metadata validation does not substitute for inspecting the actual
selected derivative. The Linux builds emitted existing unused-code warnings in
feature-limited test configurations; no warning was treated as a test failure.

An independent agent, `/root/integration_gap_review`, reviewed the source diff
and task contract without editing files or running the model. It found no
blocking issue and specifically checked signed-record relabelling, existing
guards, profiles, public API and the fixture limitation. The agent shares this
workspace and host; this is engineering review, not external authorization.

The first source-transfer preparation stopped at `git apply --check` before
any Linux test or inference: the Git archive had CRLF source while the patch
used LF. The untouched extracted files were replaced by the exact three local
changed files and checked by SHA-256 before and after the successful test unit.
The failed patch and both test streams remain in the private task directory.
The archive came from published claim `eccc13e` and has SHA-256
`1a2f300caa1fe1d0b3585bda0359b682d5513f0e680c344a1f64cbfa00c34c64`.

LF-normalized changed source SHA-256:

- `sealed.rs`: `f62f8c2ca344e703ce18d868979f8183607b0955be55aa2199c125b9a5a47dda`
- `quantized_tests.rs`: `2cd4f01c00878f22c6759886bd89b12d3b125489161f4267def8e13d0ab88920`
- `quantized_native_tests.rs`: `2365693786a658dba9fdef048ff0b8ffcbf08048f3742235d96a061e403c5c40`
- `run-linux.sh`: `34a2fb58bda08023aadca8be9bef8ec6f99dc166193ee46e4d8e69dbf1418174`
