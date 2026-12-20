# FDEC-328 verified closure

The original correction is published at `ad0c477fda9ca6a7f83265130771fffad35b1a01`, tree
`d43a6db245a3384dcbf9d5087844d7e22eb7164d`. The same-owner resumption and closure candidate
is `be596720c3a248eabb98949f441889bd6cdf90c6`, tree `e2256e15c8e0c60d83beb75753481cef24894cea`. Manual FDTasks 5.13 and the
repository rules are bound in the accompanying readiness and closure proof.
The evidence inspection used elevated Windows, Git and Python 3.13.17.
The accepted functional verification used pinned stable Rust and Cargo
1.98.0 on x86_64-pc-windows-msvc, Cargo-deny 0.22.3 and synthetic fixtures.

## Acceptance

- AC-01 passes on the original evidence. The nine exact exception fixture
  cases and all three applicable Cargo-deny license checks passed. The two
  upstream notices and the scoped policy are byte-identical to the tested
  correction. The current published REST graph carries those exact notices
  and license evidence forward under FDEC-036 and FDEC-038.
- AC-02 passes within the original pinned configurations and tested scope.
  The original focused shared schema, stable ABI, SDK example, Python and
  loopback checks passed with the outcomes and skips in
  [verification-cleanup-blocker-v1.md](verification-cleanup-blocker-v1.md).
  The earlier advisory runs returned exit 1 for the residual findings
  documented there. The parser findings cleared under the original
  check. The residual findings and their configuration limits remain
  recorded in that immutable evidence. FDEC-036 additionally records
  current locked shared schema and synthetic REST checks and preserves
  the original license and advisory evidence by reference.

## Current binding and cleanup

- `git merge-base --is-ancestor` confirmed the published source and blocker
  are ancestors. Compared `git rev-parse <revision>:<path>` for all 10
  correction paths from `git diff-tree --no-commit-id --name-only -r`.
  Nine blobs match exactly. The Python lock SHA-256 is
  `18eec4b9f9c99af735ead6287fb5eb5b27934f236e2630442c36b7312e5eaf0b`.
- `git log --format=%H ad0c477fda9ca6a7f83265130771fffad35b1a01..HEAD -- Cargo.lock` identifies only the
  FDEC-036 implementation `fb5ea0bada23ff29067b88aeb9077d87d37713e5` and the FDEC-038 implementation
  `3189ccea42d6f92e931170ff3c4759dd03ff1774`. Parsed raw `git show <revision>:Cargo.lock` bytes using
  Python `tomllib`. All 74 original registry entries match as full
  records by name, version and source, and all 103 current registry
  entries exactly match FDEC-038's locked graph. The current root lock
  SHA-256 is `75a575071b7a0958244f349204c82fb2ec4d1c35ad3ae200c86c1702a9fb6182`.
  FDEC-036's `local-verification-v3.md` is hash-bound in closure
  readiness and independently links the published graph to the
  original admitted REST probe.
- Verified the FDEC-258 Done event and its closure-proof digest, the
  original FDEC-036 dependency-admission checkpoint, the governing
  sources, and the complete published FDEC-328 resumption scope. Only
  the three FDEC-328 resumption records separate the observed remote
  baseline and this candidate.
- The owner confirmed deletion of the final previously blocked fixture.
  Both task and review contexts independently observed all three
  exact former outputs absent. `Test-Path -LiteralPath` returned False
  for `C:/GitHub/fdec328-tools`, `C:/GitHub/fdec328-isolated/target/.rustc_info.json` and
  `C:/GitHub/fdec328-isolated/target/fdec258-license-fixtures`. The detached
  `C:/GitHub/fdec328-isolated` checkout remained at `1c592b4e7664a858aea3bc03389264585704b94a`.
  The rejected cleanup was preserved in the original event stream and
  no retry was attempted. Current verification used read-only inspection.
  The only new owned checkout is reserved for record publication and
  allocator readback, followed by ordinary Git worktree removal.

An independent Codex review context outside the FDEC-328 implementation
rechecked the applicable published graph and host cleanup and accepted
evidence carryover on `0c07100c2f1e496825b86d4bb918621eb5b36149`. The resumption added
only task records. The closure request is for the first correction closure.
