# FDEC-022 source integrity progress

Candidate base: `ea82f37`; this is an in-progress hardening change to the
pinned llama.cpp build guard. The original clean-tree test relied on Git status,
which can hide tracked files marked assume-unchanged or skip-worktree. The guard
now rejects nonstandard index flags, unexpected ignored files, unsupported
tree entries and any tracked working-tree file whose raw Git blob hash differs
from the pinned commit. Git replacement objects and inherited Git repository
overrides are disabled for the source checks. It performs the source verification
before and after the native build. Only Python bytecode caches in the two noncompiled converter
directories are allowed among ignored files; the native build does not use them.

On the Windows x86-64 development workstation, all 4,607 tracked files of the
clean pinned source matched their tree hashes. The following local checks passed:

- `cargo test --locked -p fdemailclassifier-core inference`: four tests.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp inference`:
  four tests; the technical-model test is invoked separately. This was also
  run with `GIT_DIR` deliberately pointing at the main project rather than
  the upstream source, confirming that the build strips that override.
- The explicit ignored technical-model test from `cpu-backend-progress-v1.md`:
  one actual CPU load and deterministic generation, with the same random-weight
  fixture and no email or pretrained tensors.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-cpp -- -D warnings`.
- Direct execution of the built guard rejected a wrong source revision, a dirty
  checkout, both assume-unchanged and skip-worktree flags, and an ignored native
  source file. The temporary source index flags and owned probe file were
  restored; the original checkout and license were verified clean afterward.

A separate disposable negative-test checkout was partially removed by its test
cleanup; Windows refused to delete its read-only Git pack files. A subsequent
attempt to remove that task-owned checkout with PowerShell was rejected by the
automatic approval policy. It was not retried through another method and remains
on the local disk. No project data was deleted by that rejected operation.

This verifies the local CPU build boundary, not runtime model admission,
commercial model rights, GPU capability, real mail inference, FDFiles
integration or release. FDEC-022 remains In Progress.
