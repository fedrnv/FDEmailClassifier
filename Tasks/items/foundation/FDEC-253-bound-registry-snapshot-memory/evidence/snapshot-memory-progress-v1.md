# FDEC-253 snapshot-memory checkpoint

Candidate `09ce5af9cdeb8d7b1b7276559cde65f820e3c15b`, based on published
claim `9bef455`; developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Windows x86-64 and Ubuntu 26.04.1 x86-64 used Rust 1.98.0. Six lockfile,
manifest and affected model-module files had identical SHA-256 values across
both systems. No real email, trained weight, private consent or key was used.

Each registry now has an explicit per-snapshot maximum and a shared aggregate
snapshot budget; the original constructor defaults the latter to three times
the per-model maximum. Reservation precedes snapshot reads and remains attached
to the immutable bytes until their last owner drops. Active, previous, prepared
and retained views share the same accounting. Budget exhaustion or a changed
file length returns an error without changing the selected model. The exposed
status reports reserved capacity and the configured limit.

- Windows `cargo test --locked -p fdemailclassifier-core models`: PASS, 12
  matching tests. `cargo clippy --locked -p fdemailclassifier-core --all-targets
  -- -D warnings`, `cargo fmt --all -- --check` and `git diff --check`: PASS.
- Linux `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  models`: PASS, 15 matching tests with the fixture-dependent test ignored.
  Explicit `synthetic_cache_candidate_loads_before_atomic_activation -- --ignored`
  passed against the same implementation with a random-weight GGUF, SHA-256
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.
  Linux clippy with `--features llama-cpp --all-targets -- -D warnings`: PASS.
- Focused fixtures cover 16 simultaneous preparations against four slots,
  retained older views, rollback, rejected activation, hash mismatch, failed
  reads, input growth/shrinkage, exhaustion and capacity recovery. They do not
  establish model quality, production admission or physical GPU behavior.

The budget covers snapshot vector capacity, not whole-process RSS: independent
registries, allocator overhead, native contexts and sealed Linux file copies
remain separate resources. Formal task closure remains gated by active D003 and
the existing D004 admission/independent-review requirements.
