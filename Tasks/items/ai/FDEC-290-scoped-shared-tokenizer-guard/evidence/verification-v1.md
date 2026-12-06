# FDEC-290 verification

Candidate baseline is published claim `fafbf52`, with the direct compatibility
test scope amendment `9f87d3c` and accepted resume readiness `e49c393`. FDTasks
developer policy SHA-256 is
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.

An optional Linux owner-private build-time list now binds a shared native guard
to an exact sealed base, exact adapter and provider role, or to the same base
and an unadapted security role. The list is distinct from the existing
single-model list; default derivative guards remain disabled. The native
backend rehashes immutable descriptors before matching fixed context slots.
The operator must independently qualify each tuple and tokenizer. This is not a
model-use grant, proof of rights or quality, prompt binding, a production worker
or real-mail admission. No real model, real mail, CUDA, pruning, FDFiles work,
deployment or model distribution was used.

## Verification

On the owner-authorized Linux CPU host, task test units used private networking,
only `AF_ALG`, up to 4 GiB memory, no swap and up to three CPUs. All 57
LF-normalized core and Cargo files matched the isolated Linux source copy.
The private list contained only hash-verified random technical Q8 and synthetic
nonzero adapter identities; the Q8 fixture has F32 and Q8_0 tensors. A
separate synthetic canary was used only for artifact checks.

- Windows `cargo test --offline --locked -p fdemailclassifier-core
  private_shared_guard_build --lib`: **2 passed**, including malformed, duplicate,
  ambiguous, zero and oversized tuples.
- Linux release `cargo test --offline --locked -p fdemailclassifier-core
  --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
  --lib shared_binding_tests -- --ignored --test-threads=1`: **8 passed** in
  the ordinary build and **8 passed** in the explicitly configured private build.
  These include all seven profiles, original F16 behavior, authority failure,
  cancellation, fork and native cleanup. The direct compatibility test was
  updated to expect only the roles actually qualified by the current build.
- With the private test list, the same feature set and `--lib
  private_shared_guard_checks_exact_sealed_role_tuples_and_vocab -- --ignored
  --test-threads=1`: **1 passed**. It verifies all seven profiles, both exact
  general roles, unadapted security, swapped adapters, another base, an
  unsealed file, wrong purpose, Unicode input, an invalid span, cancellation
  and rejection of all 27 checked marker strings. The invalid-span check does
  not claim to demonstrate a marker crossing a valid JSON boundary.
- The exact tuple matcher unit passed for wrong bases, adapters, roles, absent
  adapters and an empty list. The old single-model private list did not qualify
  the shared derivative path.
- The directly compiled build script rejected **18** unsafe/malformed private
  input and target configurations without printing the synthetic identities,
  and accepted an owner-only list. A Cargo cache check rejected both a chmod
  change and an invalid tuple replacement with the original mtime preserved,
  then passed after restoration. An artifact canary was present in the private
  test executable and absent from the ordinary test executable; removing the
  environment variable removed it even when the private target was reused.
- `cargo build --offline --locked --release -p fdemailclassifier-core --features
  llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch` passed without
  synthetic fixtures. The ordinary release library did not contain the private
  canary. `cargo fmt --all -- --check` and `git diff --check` passed.
- An initial expanded native test did not compile due to an unqualified
  `PathBuf`; the test was corrected and all affected checks were rerun.
  Independent session `/root/integration_gap_review` identified a private-suite
  compatibility regression in the previous unconditional default-denial
  assertion. Scope was amended, the assertion corrected, and both build suites
  rerun. Its final review found no concrete blocking issue; it did not run tests.

The existing tokenizer/span check still validates the loaded vocabulary and
special tokens; it does not verify the selected prompt, current status or
revocation at publication. Same-UID/root compromise during private builds is
outside the path checks' guarantee. Private build outputs contain qualification
identities and must remain protected. FDEC-280 found one synthetic Q8 spam
change from unknown to clear; Q4 has separate invalid-output and phishing
abstention-to-clear observations. These checks do not establish which decisions
are correct or resolve the separate security-head and real-mail gates.

## LF-normalized changed source identities

| Source | SHA-256 |
| --- | --- |
| `crates/core/build.rs` | `bb6003d657144996960dc73a82e2577123a5ab3b847b91f178c23da472dee5f9` |
| `crates/core/src/inference/README.md` | `66701e148f0f4651d7190e38e2f2a6e5a9455fc3b5e7c2b49c918f6d0a037e24` |
| `crates/core/src/inference/mod.rs` | `8aefe42092288ebdef93255f3024eb0e7d5704e30d9ce5bf2dbf38165a5ab16d` |
| `crates/core/src/inference/native.rs` | `2ca8ccc9589d6ab383ba07eb0a17c1475ddd5ed404d77f0688fb90f24c7a1185` |
| `crates/core/src/inference/native/shared_tests.rs` | `dcde87636521f566708ce2274dec1176d2b44c9f524951244511dd3208e0b760` |
| `crates/core/src/inference/private_shared_guard_build.rs` | `50fa324527e306f8e7bae345ed6e39c76d3951597a5b4eab4a7661897c1376e5` |
| `crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs` | `994a93253d61a4178dc8f3d50103bb516c103a80b3ee64a5ae6060229c86c857` |
