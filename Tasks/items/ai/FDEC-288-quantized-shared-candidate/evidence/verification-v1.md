# FDEC-288 verification

Candidate baseline: published claim `fd3a6a6`; FDTasks developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The following changed source identities are SHA-256 of LF-normalized bytes:

| Source | SHA-256 |
| --- | --- |
| `crates/core/src/models/selected/profiled.rs` | `41882297c47c2d4c9dee58c402ae3e75b4c20a6d0db072ddbed8c6d29b154ad1` |
| `crates/core/src/models/selected/manifest/shared.rs` | `b9465187f0f48af5b6b1ff0a1e2ac7964871100ee78ffe44119bbc9a72f8d5d3` |
| `crates/core/src/models/selected/manifest/shared/quantized.rs` | `2e75f0a0011f7404ca3d1e57262ed02adbcc7e085b4dae592f2616755cd7944f` |
| `crates/core/src/models/selected/tests/shared_binding_tests.rs` | `04aef39cb59491f2bcdf795639cfc9ae1f310d3c85fca27fbdb7f8f2da3a7404` |
| `crates/core/src/models/selected/tests/shared_binding_tests/quantized_tests.rs` | `da39700382c08a0526aac469ec5445e6e1956f80c2a475110c8e66b5188df300` |

## Checks

- On the owner-authorized Linux CPU host, in a systemd unit with private
  networking, only `AF_ALG`, 3 GiB memory, no swap and two CPU quota:
  `cargo test --offline --locked --release -p fdemailclassifier-core shared_binding_tests --lib`:
  **10 passed**. The four derivative tests use synthetic bytes and signed
  fixtures; the six existing tests cover the original F16 shared preparation.
  Seven profiles in each of two declared formats have exact metadata and model
  reservation checks. Tests exercise seal immutability, quota rollback, record
  tampering, role swaps, duplicate fields, separately valid but mismatched
  issuer, installation, description and status, signature failure, language,
  revocation of either grant, signed grant replacement, recheck invalidation,
  recovery and a forked preexisting view. The complete Linux source input was
  compared against 55 LF-normalized public working-tree and Cargo files: zero
  mismatches. No actual model, email or private identifiers were used.
- Windows: `cargo test --offline --locked -p fdemailclassifier-core profiled --lib`:
  **3 passed**, including the pre-existing profiled preparation and rollback.
- `cargo fmt --all -- --check` and `git diff --check`: passed.
- Independent session `/root/integration_gap_review` reviewed the design and
  changed boundary. It identified missing retained format and an insufficient
  budget assertion; both were corrected and reviewed again. Its subsequent
  recommendations to assert the exact budget error and verify the replacement
  signed grant independently were applied and the Linux tests rerun. The
  reviewer found no remaining concrete blocking issue and did not run tests.

## Scope and limitations

The independently configured original and derivative use documents must share
the issuer, installation, description, language and exact status observation.
The derivative grant signs the SHA-256 of a strict lineage record naming the
original manifest and base, derivative, format and both role-specific adapters.
Only the derivative and selected adapters remain in sealed, budget-accounted
model snapshots; the original model files are streamed and verified, not held.
PID checks and failed rechecks deny observations. No native or production
inference interface is provided.

The issuer's signed lineage is an assertion, not proof of actual quantization,
file format, lineage, model quality, legal rights, trustworthy time, current
status, durable rollback protection or publication fencing. These are separate
host and qualification responsibilities. FDEC-287 found Q4 output differences
and an invalid result; no Q4 or Q8 is admitted by this task. Real-model
evaluation, a guarded native bridge for derivatives, security qualification,
real-mail authority, FDFiles integration and release remain separate work.
