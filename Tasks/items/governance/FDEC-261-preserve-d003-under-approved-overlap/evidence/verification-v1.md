# FDEC-261 native overlap verification

## Candidate and scope

The FDEC-261 candidate starts from published claim `a2fba87` and changes only
the native 5.6 task-admission scheduling decision. The owner-authorized and
hash-bound D004 and FDEC-032 decisions retain D003 as an active development
Epic; native projection accepted the active set but the per-task admission
entry point rejected D003. The new D003 continuation checks the exact pair or
triple through the existing owner-event identity check. It changes no D003
task or parent dependency deferral, D004/Python exception or Epic closure.

## Local checks

Windows PowerShell, existing published project records and a separate isolated
clone with synthetic readiness and verification evidence. No model, email,
credentials, CUDA, external deployment or release was involved.

* `powershell -NoProfile -File scripts/validate_tasks/test-d003-overlap.ps1 -Root C:\GitHub\FDEmailClassifier -FixtureRoot <new-isolated-fixture>`:
  passed owner-event, active-set, parent, task identity, action and existing
  closure negative helpers. All five actual admission actions passed for a
  synthetic FDEC-260 readiness; actual close without task-local verification
  failed as required. This is not a real FDEC-260 closure. The initial attempt
  without an explicit root failed before loading the test because the script
  parameter default resolved incorrectly; it was corrected. The default has
  since been moved into the script body; the verified invocation supplies Root.
* `powershell -NoProfile -File scripts/validate_tasks/test-python-overlap.ps1 -Root C:\GitHub\FDEmailClassifier -Quick`:
  passed existing owner-identity and negative checks, actual repository
  projection and FDEC-032 resume admission; premature close was rejected.
* `powershell -NoProfile -File scripts/validate_tasks/test-rust-overlap.ps1 -Root C:\GitHub\FDEmailClassifier`:
  passed existing owner-identity and negative checks, actual projection and
  FDEC-026 claim, dispatch, resume and execute admissions; its premature close
  was rejected.
* `powershell -NoProfile -File scripts/validate_tasks/test-d003-dependencies.ps1 -FixtureRoot <same-isolated-fixture>`:
  passed real entry-point rejection of an unfinished FDEC-260 task dependency
  and, separately, an unfinished D003 parent dependency for FDEC-087. The
  synthetic fixture uses the effective amended FDEC-087 dependencies and their
  governing rule, and checks that original prerequisites are Done.
* `git diff --check`: passed before staging and checked on the candidate.

An independent agent reviewed the implementation and test design. It confirmed
that the new scheduling flag is not used to defer dependencies and requested
additional actual-entry-point task and parent dependency negatives. The two
synthetic fixture issues identified in review were corrected before execution.

## Boundaries

Successful task-level scheduling remains distinct from task ownership,
complete readiness, current rights, genuine evidence and actual model admission.
The local native validator retains its qualified 5.6 identity; this does not
claim a 5.7 native scheduler. The explicitly named isolated public-record test
fixture is retained for inspection rather than silently deleting it. Existing
accepted records and previously rejected cleanup targets are preserved.
