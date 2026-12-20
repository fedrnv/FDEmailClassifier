# FDEC-052 local admission of the dormant publication graph

The published owned resumption is `38937e7e10b396f09083b55d90ec965e24f1bcbe`.
The tested and published source is `d57f6598059983dee6ef880be9f1d5e89ac58e6b`
and tree `393680bf5809293ac1c433dc2a62a4a3276e42a9`. Manual FDTasks 5.13 policy
SHA-256 is `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`
and repository rule SHA-256 is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

## Reviewed static graph

- The template permits explicit `workflow_dispatch` for the exact repository,
  main ref and installed workflow ref. Bash checks the protected approved
  source SHA. Checkout is pinned to
  `3d3c42e5aac5ba805825da76410c181273ba90b1`, uses the event SHA and disables
  persistent credentials. The pinned checkout metadata identifies its Node 24
  main and post steps, with LFS and submodules disabled by default.
  [Pinned checkout metadata](https://raw.githubusercontent.com/actions/checkout/3d3c42e5aac5ba805825da76410c181273ba90b1/action.yml)
- PowerShell invokes only `Stage-Release.ps1`. It checks Git HEAD, protected
  release inputs, the exact committed approval and recipe, artifact identity,
  compatibility, signed manifest, verifier and trusted key. It checks the
  separately provisioned publisher before and after the copy and invokes
  the operator-pinned FDEC-051 verifier only for the staged artifact's
  signature and integrity. It writes the one-target handoff after verification.
- Bash then invokes `python3 -I -S` with the explicit staged publisher path.
  Isolated mode excludes the artifact directory and ignores `PYTHON*` inputs.
  Disabling site initialization excludes site customization. The pinned
  standard-library helper validates GitHub, release and target metadata,
  obtains a scoped OIDC token, uploads the exact plan and approved artifact,
  and checks the receipt. No task, package behavior or Epic test is reachable.
  [Python command-line documentation](https://docs.python.org/3.11/using/cmdline.html)
- The exact upstream publisher at FDUpdate
  `08eb43300c7052902f57b722586ba7e564009e9f`, path
  `docs/examples/github-actions/fdupdate-publish.py`, has Git blob
  `a3fe66d84a11b0f0091c4ec2e7842956c0837088` and SHA-256
  `b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08`.
  The deployment must support publication without a required attestation
  because this helper supplies only plan and artifact.

A separately authorized installation must use the exact LF template blob
`4c697c9ca2137329c9b5afec1f79d37d46672e0e`, SHA-256
`24ed163ea4169c3e913f91f65e4c2ae301f78d904cea0265429ff37c16ef3fda`.
The stager remains blob `d0f97353ad8f7e6cae4564b61dfc14431ac87f4e` with SHA-256
`ad212061fae2cbccaf9441b174764955e94bd49a39d1b919828cb332c21ef35b`. The
local workflow gate checks these three tracked inputs by exact SHA-256 and
unfiltered checkout-to-index equivalence when the installed path is present.
The tested gate SHA-256 is
`87fc5c02c7beba81f3a9c92cbaef05798f2ed77b38096e66acd3d183177fce3c`.

## Local verification and cleanup

- PASS `powershell -NoProfile -File docs/release/rollback/test-workflow-policy.ps1`.
  The existing policy fixture retained the historical empty, build-only,
  and build-plus-cleanup checks. The exact publication copy passed both
  staged and committed fixtures. The guard rejected extra workflows,
  unstaged publication, absent or untracked inputs, edits and index mismatches
  for each publication input, CRLF workflow bytes, missing stager and staged
  removal of a published workflow. The fixture removed its disposable Git
  repository on exit.
- PASS `cargo build --manifest-path scripts/release/Cargo.toml --locked --offline`
  and `python -I -S -B scripts/fdupdate/test_publication.py --upstream C:/GitHub/FDUpdate <owned-scratch> <compiled-verifier>`.
  Windows PowerShell 5.1.26100.33648, CPython 3.13.17, Git 2.45.1.windows.1 and
  Rust/Cargo 1.98.0 exercised SDK, CLI, server and separately admitted model
  handoffs with synthetic signed fixtures and mocked transport. The cases
  covered exact isolated invocation wiring, case-insensitive reserved-name
  rejection, signed input mismatches, scoped upload, lost-response retry,
  conflict and receipt validation. The synthetic local verifier SHA-256 was
  `81581060bf88c52578a42e0b8dc7f627ba2b5da0902217bde5e68c515a8abf3e`.
  The FDEC-340 helper removed its scratch directory on exit. Both scratch
  lifetimes were empty on readback before the source commit.
- PASS `git diff --cached --check` and
  `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` for the
  exact candidate, including all 223 task and Epic records. The authoritative
  source readback contained only `build.yml` and `cleanup.yml` in the
  workflow directory.

## External blocker and exact restart condition

Obtain authorized FDUpdate administrator confirmation of the actual public
repository, exact GitHub repository/workflow/environment/ref binding, the
supported provisioning route for `bound_targets` and the exact registered
target tuples, compatible provenance mode, public presentation and signing
authority. The owner reported that this repository is unconfigured.

Independently review the exact activation candidate and qualify the real
restricted Linux x64 runner, including trusted commands, shell startup
and Git configuration, read-only runner inputs, pinned verifier, key and
protected environment. Obtain release and license approvals for the precise
signed manifest and artifact, plus independent model admission and
redistribution rights where applicable. Only a separately authorized operator
may install the exact workflow and explicitly authorize a real dispatch.
The local verification did not provision, activate, dispatch or release.
