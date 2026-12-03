# FDEC-257 verification

Candidate based on published `f6c4aa6` and the working-tree changes to the
native validator. Developer policy remains 5.7; native scheduling qualification
remains at its existing 5.6 boundary.

- `powershell -NoProfile -File scripts/validate_tasks/test-rust-overlap.ps1`:
  PASS. On a clean local clone, the actual repository projection and production
  admission entry point accepted claim, dispatch, resume and execute for
  FDEC-026 with the exact published owner decisions; direct close rejected the
  unfinished D003 dependency. Direct helper checks covered all six approved
  D004 software identities, each action and approved active set, and rejected
  unrelated tasks, wrong parent, another Epic, close, absent and changed
  authority. FDEC-032 helper behavior remained bounded.
- `powershell -NoProfile -File scripts/validate_tasks/test-python-overlap.ps1 -Quick`:
  PASS. The current published D005 active state, actual FDEC-032 resume and its
  blocked premature close were checked in another clean local clone. The
  default full-action test remains available. The fixture accepts an already
  active D005 without writing a duplicate activation event.
- `git diff --check`: PASS. Both test clones were removed by the test scripts.
  The tests used synthetic readiness and no model, weights or real mail.

Only a parent-Epic prerequisite is deferred. An independently declared task
prerequisite is retained, including if its identity matches the parent
prerequisite. All task ownership, source-state, identity, release, rights,
privacy and model-admission checks remain unchanged. After verified closure,
refresh and resume FDEC-026 in a fresh task-scoped turn for an individual
cancellation handle; then return to FDEC-032. This is no authorization to
use real mail, trained weights, CUDA or deploy.
