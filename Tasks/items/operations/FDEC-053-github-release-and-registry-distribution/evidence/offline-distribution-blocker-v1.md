# FDEC-053 offline distribution verification and blocker

Published claim: f1b573d1e2f9991d90934f95847f1b07ad00bf34.
Verified source: ea2a29b8458aba1df22eafa5abb29ad0e091533e.
Tested source tree: fa5ceed9fdc6a3ffcef863501b69c46d47ceb848.
FDTasks 5.13 policy SHA-256:
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
Repository rules SHA-256:
d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
Environment: gpt-6.2-sol manual task context, Windows administrator token,
Git 2.45.1.windows.1, Windows PowerShell 5.1 and Node.js 24.22.1.

## Offline outcomes

- Local AC-01 dry-run portion: node --check scripts/publish/dry-run.cjs
  and node --test scripts/publish/test-dry-run.cjs passed. The CLI
  accepted four synthetic destinations in one plan and an archive-only
  plan, verified the whole SHA256SUMS inventory and printed exact candidate,
  source, file, target and checksum identities with issuance disabled.
- AC-02: the same harness passed 18 rejection cases. These covered exact
  version and source identity, malformed or unsupported fields, changed
  destinations, path traversal, case collisions, incomplete/extra/duplicate
  checksums, absent bytes, altered bytes, symlink redirection and a publish
  mode attempt. Every case returned a nonzero exit, no partial report and
  preserved the input file snapshot. All 20 tests passed after a separate
  draft review clarified signature boundaries and tightened identity checks.
- Owner amendment: the CLI and runbook provide free Apache-2.0 code and
  commercial/FDFiles usage wording, preserve the separate terms and notices
  for third-party components, and call for contents review and separate
  model and dataset admission. The synthetic fixtures do not establish
  redistribution eligibility for any real artifact.
- Source scope: git diff --cached --check and powershell -NoProfile -File
  scripts/validate_tasks/repository.ps1 passed on the exact staged tree.
  The three changed source paths are in the allowed scripts/publish and
  docs/release scope. No hosted workflow was added.
- The tests used TMP and TEMP under the repository's ignored local directory.
  The synthetic harness removed its fixtures, and read-only inspection found
  no matching test scratch. The newly owned checkout was scheduled for
  cleanup after exact publication of this checkpoint.

## Blocker and restart

The local CLI validates only declared target bindings, artifact bytes and
checksum receipts. It does not open archives, evaluate package metadata,
verify signatures or determine license and credential authority. It uses
illustrative, constrained candidate naming for one crate, wheel and OCI
archive per plan and supports a GitHub archive-only candidate. Registry
ownership, availability and visibility remain unverified. FDEC-323 and D007
supply an accepted SDK source archive recipe and checksum verification.
FDEC-050's staged package evidence and FDEC-051's local signing draft are
blocked, pending published verification. Cargo retains development metadata
and publish=false, and PyPI development packaging is not clearance. FDUpdate
continues on its separate published FDEC-052 route with its own blocked
live gates.

Revalidate the exact published claim and governing inputs before resuming.
Resume release implementation after FDEC-050 qualifies any hosted graph and
the normal validator admits it, and FDEC-051 provides the accepted verifier.
Resolve the FDEC-055 version policy, verify exact signed, compatible,
license-cleared assets and prove scoped target and credential readiness.
Production issuance additionally needs the applicable D008 integration and
independent review, release acceptance, and separate explicit operator
authorization for the exact release and any manual dispatch. The real release,
tag, registry, credential and hosted effects were not exercised in this task
turn. There is no Done event or version request.

## Source file SHA-256

- scripts/publish/dry-run.cjs 4b00e4ff468c334d1532ccbe531425ccd4ad57c12979e9749380daeedaf0300c
- scripts/publish/test-dry-run.cjs bef50ea6d73569842a77f478e72b1a505621b868ed2594b0c48cd0cdbacab141
- docs/release/public-distribution.md de258527a9c89cac965b4047f23cbb6adb03bdf93319ecae71102b39e62ba3dc
