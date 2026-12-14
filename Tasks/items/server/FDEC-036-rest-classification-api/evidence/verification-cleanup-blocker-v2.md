# FDEC-036 verified source and retained cleanup blocker

Published source fb5ea0bada23ff29067b88aeb9077d87d37713e5, tree
ed1f5b66348c55b97c2d6fa2300345060883dc96. Owned resumption read back at
9352dccbcbf34070ad970356ca8b609febe0949f. Exact TASK, rule sources and streams
are bound in readiness-resume-v1.json. FDTasks 5.13 policy SHA-256
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
Repository rules SHA-256
d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8a.
Execution used owner-selected gpt-6.2-sol, an enabled Administrator token,
stable Rust and Cargo 1.98.0 on x86_64-pc-windows-msvc, and synthetic inputs.

## Verified behavior

- AC-01 and AC-02 passed with cargo test --locked -p fdemailclassifier-server.
  Three actual loopback HTTP tests exercise health, version, the served OpenAPI
  and shared result schema, strict decoded-email objects, single classification
  and ordered batch responses, pre-submission validation, body and batch caps,
  stable error statuses, publication revocation and recovery. Positive
  classification uses the existing fixed synthetic worker behind a test-only
  adapter. The live host adapter invokes the SDK, with host authorization
  before submission and a host grant check at publication. The synthetic
  harness does not confer real runtime or input admission.
- cargo build --locked -p fdemailclassifier-server --bin fdemailclassifier-server
  passed. The built standalone executable returned status 0 for help/version
  and their aliases, status 2 without arguments or with wildcard/hostname bind
  arguments, and served loopback health and a 503 unavailable error for both
  valid synthetic classification request shapes. The process emitted no
  request content or diagnostics during the smoke test and was stopped through
  the owning process handle.
- rustfmt --check --edition 2024 crates/server/src/lib.rs crates/server/src/main.rs
  passed. cargo clippy --locked -p fdemailclassifier-server --all-targets
  --no-deps -- -D warnings passed. cargo test --locked -p fdemailclassifier-core
  --lib schema::tests passed four directly affected shared result-schema tests.
- The staged authored diff passed git diff --cached --check with only the exact
  third-party notices excluded from the whitespace check. All 29 registry
  archives added to the service graph matched Cargo.lock and the audit table.
  All 44 upstream notices matched archive bytes, including both existing
  matchit notices. Every pre-existing registry lock record was unchanged
  relative to the published FDEC-328 correction. Candidate root lock SHA-256
  a8f67ec93f1649c7218d98f6f6824e66ffe75c26f01a8078f471fe2265ee7a1d.
- Official Cargo-deny 0.22.3 executable SHA-256
  634edbb3b40146edad493c73167f40d39f83635488282b2ee16ce122119b2552.
  cargo deny --locked --manifest-path Cargo.toml --config deny.toml check licenses
  passed on the actual root workspace with the REST graph. The exact matchit
  exception was used. The existing Python-only exception was unused there.
- cargo deny --locked --manifest-path Cargo.toml --config deny.toml check advisories
  returned exit 1 for the existing RUSTSEC-2026-0620 curve25519-dalek 4.1.3
  finding. The three prior JSON findings cleared and Serde was no longer yanked.
  There were no Rust flags, forced cfg or AVX-512 target features in this
  configuration. The actual build script emitted 64-bit and simd cfgs, with no
  nightly cfg. The exact affected Dalek backend requires nightly for 4.1.3.
  The finding remains visible and the advisory policy is unchanged.
  [Official RustSec advisory](https://rustsec.org/advisories/RUSTSEC-2026-0620.html).
  FDEC-328 documents the separate Python findings and FDEC-047 retains
  distribution qualification.
- The native repository validator with an absolute checkout root passed all
  208 records on the resumed baseline. Its relative-root invocation failed
  the historical identity migration and was corrected to pass the absolute
  path. This compatibility validator does not qualify native 5.13 admission.

## Ownership and restart condition

The managed build directory was disposed and the standalone smoke process
exited. The implementation is published and was read back from main.
Before disposal of earlier task artifacts, the full retained checkout diff
was confirmed byte-identical to the patch SHA-256
b0076b2c9a7359989c506121a31ca719fc0f57825dfd3d83e5dde5e61af232d3.

The automatic command approval policy returned blocked by policy before
executing the command that would reconcile and clean
C:/GitHub/fdec036-isolated through Git worktree ownership, then remove the
single exact C:/GitHub/fdec036-tools/rest-candidate.patch and its empty
containing directory. No part of the rejected invocation ran. The retained
checkout remains at bfbe7144714e1f0dc98d9f764f688f7bcca7d921 with the
original pending changes, and the original patch remains. No retry or alternate
cleanup route was attempted. This denial is separate from the FDEC-328,
FDEC-032 and D011 cleanup denials.

The host owner can clear and attest those exact owned leftovers, or explicitly
authorize the exact cleanup through the command policy. Refresh authoritative
main after that and revalidate the claim, rules and verified source before
recording cleanup, Done and the first version request. There is no request yet.
The cleanup blocker does not change the published REST source. FDEC-037 has
no direct item dependencies and can independently revalidate the REST
implementation within its own accepted scope. This record grants no successor
claim, external listener, real runtime use, deployment or release authority.
D006 targeted gate FDEC-041 and independent review FDEC-042 remain separate.
