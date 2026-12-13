# FDEC-322 verification

Published source 40b12eb92a9e55932e254d6a8e4156102dceec17, tree 6f0c13c71f9d96cff03949a09f495c6e59c9a799.
Exclusive claim 6ed69e892c5859494142575f4b2d8b3f3e47cc21.
FDTasks 5.13 developer policy SHA-256 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
Repository rules SHA-256 d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
Windows PowerShell 5.1.26100.33648 and Git 2.45.1.windows.1.

| Check | Command | Result |
| --- | --- | --- |
| AC-01 and AC-02 | powershell -NoProfile -File scripts/validate_tasks/test-d003-membership-projection.ps1 | PASS. The historical projection contains 69 members before the recovery and 68 at the recovery, with one FDEC-260. The current reader preserves Cancelled FDEC-259 and Done FDEC-260. Tampered, unpublished and duplicate declarations and invalid membership cardinality reject. An unrelated fixture cancellation naming FDEC-260 retains its own Epic membership. |
| AC-02 | powershell -NoProfile -File scripts/validate_tasks/repository.ps1 | PASS. The production reader projects 202 records and accepts the immutable history, dependency graph, version requests and hosted publication boundary. |
| Admission smoke | powershell -NoProfile -File scripts/validate_tasks/admission.ps1 | PASS for immutable baseline and dispatch admission inputs with the default command. Native 5.13 activation remains false. |
| Scope | git diff --cached --check and scoped review of source and accepted history | PASS. Recovery authenticates the exact declaration, ancestors and original blobs. Both original task histories, original D003 membership events, gate and review records are preserved. |

The focused disposable fixture worktrees were removed. The original untracked
workspace paths and parked draft were preserved. Synthetic development evidence
covers this correction. D003 remains active and its Epic closure is outside this
correction. The first-closure request awaits allocation.
