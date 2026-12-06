# FDEC-292 verification

Source baseline: published claim `4e05304`; changed LF-normalized source
identities are listed below. Developer policy SHA-256:
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.

The internal quantized session now binds the selected general roles to prompts
parsed from its retained, authenticated candidate and invokes the existing
controlled classifier. The security operation uses the unadapted role and the
existing guarded canonical-input feature path. The native group, input token,
prompt instances and constructors remain inside a private implementation
module; no raw model handle or public classifier entry point is added. A
session rechecks both signed inputs before the operation and through a
host-supplied callback afterward. Failure, cancellation or unwinding clears
the retained observation. Within an operation it rejects a backward clock,
revision or revision floor and conflicting status bytes at the same revision.

These are point-in-time checks over host-supplied inputs, not proof of their
freshness or an atomic publication fence. The host must provide trusted status,
time and rollback protection across operations and restarts. No production
worker, FDFiles integration, current permission, real-mail use or release is
established by this task.

## Focused verification

On the owner-authorized Linux CPU VPS, isolated systemd units used private
networking, restricted address families, a 4 GiB memory cap, no swap, at most
three CPUs and bounded task count and duration. No trained weights or real or
historical email were used. Tests used the previous hash-checked random
technical Q8 and synthetic LoRA files. The attached generators expanded those
artificial values to a 1,024-feature synthetic Q8 encoder and two matching
artificial adapters; this is a repeated-value fixture, not a trained model.
The generated encoder SHA-256 was
`197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7`,
and the adapters were
`50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1` and
`34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57`.
These identities are only for artificial public-code test fixtures.

- Linux `cargo test --offline --locked --release -p fdemailclassifier-core
  --features llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
  --lib bound_shared_roles -- --ignored --test-threads=1`: **5 passed** in the
  ordinary build and **5 passed** with an explicit synthetic private tuple
  list. The ordinary build denied unqualified guards; its test that requires
  qualified general roles returned early. The private test exercised all seven
  profiles, safe general inputs, absence of roles, and all 27 marker strings
  in each of the three roles. A successful general call may be the existing
  safe fallback from a random model; it does not prove a valid prediction.
- The 1,024-feature test opened a synthetic shared base with both adapters and
  security selected. Security features were finite and matched the unadapted
  context before and after the two adapter-context calculations. The adapter
  calculations used the test-only `test_features` method; they differed from
  each other, but were not individually compared with the base. This does not
  measure real model quality or a complete worker.
- Two separately signed synthetic candidates with short and long prompts
  produced the expected distinct behavior in both roles. A separate negative
  test changed each role's signed canonical prompt digest independently and
  confirmed rejection. The present manifest schema maps both roles to the same
  `runtime-contract.json`; the test cannot detect a swap of identical prompt
  objects or claim support for different role-specific files.
- Negative cases covered missing fresh input, revoked original or derivative
  grant, expired status, clock/revision/floor rollback, conflicting status at
  one revision, backend error, cancellation and callback panic. Failures
  invalidated the retained observation. The positive helper for these status
  cases uses a test-only operation; actual general and security calls are covered
  separately above.
- The attached `check-private-boundary.py` ran four independent compile
  attacks from the facade: forging a prompt, obtaining native inputs, taking
  the group and swapping session prompts. Each failed with the expected Rust
  privacy error; the task-owned source copy was restored and rehashed.
- Linux original/quantized shared bridge compatibility suite: **12 passed**,
  including original F16 profiles, cancellation, fork and cleanup. This run
  preceded only later changes to the task's test code; its executable product
  inputs were identical. The updated fork test was then run separately and
  passed, confirming that all three new methods reject an inherited session.
  A Linux release build with the shared feature and
  without `synthetic-fixtures` passed. Windows `cargo check --offline --locked
  -p fdemailclassifier-core`, targeted Rust formatting, diagnostic Python
  syntax, and `git diff --check` passed.
- Independent session `/root/integration_gap_review` reviewed the design and
  final diff. Its findings on forgeable sibling capabilities and retained
  observation after failures were corrected; its final review found no
  remaining concrete blocking defect. It did not run the tests. The first
  Windows/Linux source-hash comparison command failed because Windows
  PowerShell lacked `SHA256.HashData`; the corrected comparison passed for all
  five files below. The functional checks were not retried unchanged.

Neither the synthetic guard list nor synthetic signed documents provide model
use authority. FDEC-280's Q8 security decision difference and the Q4
invalid-output and phishing findings remain unresolved. No inference-quality,
security-accuracy, service-capacity or model-distribution conclusion follows.

## LF-normalized changed source SHA-256

| Source | SHA-256 |
| --- | --- |
| `crates/core/src/inference/mod.rs` | `ffd03faf98c3d105c9315ac7e4154a0cb21c3d8ec012fb1a868dffc1608f6e02` |
| `crates/core/src/inference/native.rs` | `6466f03af744d4c19acb18a66c7f83aff53180442eb70a9a7678890ccbc59161` |
| `crates/core/src/models/selected/manifest/shared/quantized.rs` | `6ebce966728061f595e04c3f41a50d1dd134900f5fb16cb6b4923fb9bda737f2` |
| `crates/core/src/models/selected/manifest/shared/quantized/sealed.rs` | `294d6e2635475b3934759c3a8220208393eaa400c1560385ece19bd02a80d51d` |
| `crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs` | `820ae1d9dcca3b45dfa069ec2423f84d839731c6ccaa89fcf1dc751a4084fcdf` |
