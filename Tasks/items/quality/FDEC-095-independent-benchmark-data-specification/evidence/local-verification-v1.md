# FDEC-095 local verification

Published and read-back source: 733a43629df7314542dc07af63480ec7c981f4c5
Source tree: a4e592c6b38dd54aeeb986ac5e8cbbc908c2301f
Exact exclusive claim: 6185b96463102f480f920d36b25a117d21c88e5a
Owner and model: codex / gpt-6.2-sol
Governance: manual FDTasks 5.13, policy SHA-256 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
Task SHA-256: bc3e7b93e1c1c881399f684d3a8ff5286fad8adfc8078357d8e4ebd4398956dd
Repository rules SHA-256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
Environment: Administrator token, Windows x86-64 MSVC, Rust/Cargo 1.98.0 and
PowerShell 5.1. CPython 3.14 managed local temporary outputs and ran checks.

## AC-01 and AC-02

- PASS. cargo test --locked --offline --manifest-path benchmark/spec/Cargo.toml
  --target-dir <managed-temp>/target. Eight contract tests and one actual CLI
  integration test passed. Technical fixtures exercise exact-byte and target
  binding, canonical 12-topic and independent security vocabulary, action
  assessment, empty and mixed cohorts, and missing admissions. Evidence checks
  cover missing, denied, malformed or expired simulated consent and the
  issuance/expiry boundary. Tests reject all five exact provenance collisions,
  near overlap at the inclusive 80 percent boundary, and intra-corpus identity
  and exact/near content duplicates. Public evaluation requires separate
  evaluation and redistribution grants.
- PASS. The built CLI ran on an invented payload-field injection and a matching
  temporary pinned authority. It returned exit 2, empty stdout, and exactly
  malformed_corpus on stderr. Input JSON files were byte-identical after the
  invocation, with no emitted JSON. The CLI integration test independently
  exercised safe rejection of an invented sensitive-looking file name.
- PASS. cargo fmt --manifest-path benchmark/spec/Cargo.toml -- --check.
  cargo clippy --all-targets --no-deps --locked --offline --manifest-path
  benchmark/spec/Cargo.toml --target-dir <managed-temp>/target -- -D warnings.
  Every one of the 74 registry entries matched a root Cargo.lock name, version,
  source and checksum. The initial detached lock resolved three newer
  transitive packages, then pinned the existing root versions before testing.
- PASS. All documentation links and local schema references resolve.
  The typed checker validates admissions and canonical semantics. An offline
  generic Ajv validation probe found the package unavailable in its cache.
  No package was downloaded. No generic Ajv pass is claimed.
- PASS. git diff --cached --check. Native compatibility validation before
  publication passed 208 records using powershell -NoProfile -File
  scripts/validate_tasks/repository.ps1 -Root (Get-Location).Path.
  This compatibility check leaves native FDTasks 5.13 admission unqualified.

Exact fixture corpus and authority SHA-256 are 6e1b4746e22d6637812585ac764b4051e2d4a43d21c52eeeb7e5ac0c819fe6c7 and 46d355aa33b575f946264ba553888df8a375cde0fef539c8c668b905782c36f4.
All fixture data and mocked authority decisions are invented and limited to
technical verification. Real email and authority evidence were unavailable
and were not accessed. There is no model evaluation, corpus rights grant,
training, measured model quality, or hosted verification.

## Cleanup

Both managed build lifetimes completed and removed their exact owned test
outputs. The final managed target and generated injection fixtures were
verified absent. The offline dependency discovery log was removed by its
single exact owned file path. After source readback, the clean isolated
implementation worktree C:/GitHub/fdec095-isolated was removed through Git
and verified absent. This closure uses a separate clean checkout solely for
validation, publication and readback. The owner-denied other-task resources
were left intact. The D012 gate and independent review remain separate tasks.
