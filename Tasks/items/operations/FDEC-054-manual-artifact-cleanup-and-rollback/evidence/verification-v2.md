# FDEC-054 verification of the published cleanup workflow

Source commit `26e7edb903d946cea2619d448f77f95c19c6f45d` has the tested tree
`8ae5ef82ef3d90970ca701a3ef2ceecc50cfdb4b`. The exact published resumption is
`04451c4e36f89ef7333cc561a22ebf4a81063636`. The manual FDTasks 5.13 policy
SHA-256 is `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
Repository rules SHA-256 is `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
Checks used an isolated Windows LF checkout, Windows PowerShell
5.1.26100.33648, Git 2.45.1.windows.1 and Node.js 24.22.1.

## AC-01

- The installed `.github/workflows/cleanup.yml` is byte-identical to the
  reviewed template at Git blob `41fe6e700d94918213adfd4d2775374adda9830d`
  and SHA-256 `1855f5f17d7a66d2cc8b4597b8d2665228f189002b8c478b18770f55efdf5795`.
  The sole trigger is `workflow_dispatch`, with only `actions: write`.
  The only reachable command is Ubuntu Bash invoking one inline Node script.
  It reads workflow context and one cutoff clock, enumerates and validates the
  complete same-repository artifact inventory, and issues deletes for eligible
  IDs. The job has no source checkout, reusable action, test stage, package
  publication, deployment or release rollback command.
- `node --test docs/release/rollback/cleanup.test.cjs` passed all seven tests
  against the installed workflow using a fixed synthetic clock and mocked
  GitHub REST responses. It verified pagination before deletion and preserved
  artifacts at the exact ten-day boundary and newer.
- The runbook's Actions section identifies the installed manual workflow.
  Its published release rollback procedure is unchanged from the prior focused
  review in `offline-verification-and-hosted-blocker-v1.md`. That review bound
  the approval, retention, trust, and host recovery procedure to FDUpdate
  `08eb43300c7052902f57b722586ba7e564009e9f`. The runbook identifies exact
  release recovery paths and requires authorization before applying them.

## AC-02

- The mock REST cases passed for absent configuration, malformed or repeated
  inventory items, incomplete or failed listings, foreign pagination links,
  harmless DELETE 404, successful DELETE 204 and terminal unexpected delete
  status. The tests used no credentials or network.
- `powershell -NoProfile -File docs/release/rollback/test-workflow-policy.ps1`
  passed in an owned ignored Git fixture. The graph admitted a historical empty
  inventory, the reviewed build-only inventory and the exact installed pair.
  It rejected an unindexed cleanup, extra indexed and unindexed workflows,
  edited checkout and indexed cleanup bytes, missing cleanup, staged removal
  of either published workflow, and a modified pinned build wrapper. It passed
  again after restoring the fixture and removed the fixture on exit.
- `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` passed
  with 221 records, immutable history, graph, requests and the hosted publication
  boundary. `git diff --cached --check` passed and the staged source review
  confirmed only the five expected paths, preserving the original build pins.

No hosted workflow was dispatched, no artifacts were deleted, and no release
or installation was changed. The D008 integration gate and independent review
remain separate from this item verification.
