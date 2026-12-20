# FDEC-339 independent review

Verdict: Accepted for published source `fe675f8143340f7db19d989a5201d45254276ec8`.

The reviewer did not implement the change or own the task claim. The review
covered the original published scope and the successor for the legacy timestamp
finding. GitHub main was verified at the candidate SHA before review. The claim
is `945153e69dd53fed0cc45b6d4fe43489f1314095` and the fixed pre-recovery baseline
is `17a010b2b8d0f390a6c98777110a008311e21773`. Policy identity is the manual
FDTasks 5.13 SHA-256
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.

The successor confines fractional and quoted timestamp syntax to the exact
ordinal path, mode and blob shared by the fixed pre-recovery tree, the newest
common published first-parent snapshot and the target HEAD. Legacy syntax also
requires the matching index and checkout Git identities. The eight earlier-than-
definition events retain their separate, exact owner-authority checks for path,
mode, raw SHA-256, Git blob and first-parent publication. The task-record diff
from the baseline is append-only. The changes from the first source leave task
projection logic unchanged, so the exact projection replay in
`verification-v1.md` still covers task state and publication order.
`verification-v2.md` records the affected checkout, index mode and exact copied
path checks. Manual FDTasks 5.13 and the prior native 5.6 qualification boundary
remain as documented there.

Independent checks used Windows PowerShell, Git, Administrator rights and
managed LF worktrees. With the successor reader and a fixed trusted clock of
`2026-12-20T13:12:00Z`, `Assert-TaskChronology` accepted the exact older published
snapshot `ac9258c31ae83c3be54c732819edb6f1cd76c155`. It rejected the original
FDEC-078 fractional timestamp fixture both when the event was uncommitted and
after a new local commit above the older snapshot. The rejection identified the
fixture path and invalid timestamp. The historical fixture was removed.
`powershell -NoProfile -File scripts/validate_tasks/repository.ps1` passed with
this review record staged, reporting 221 records, immutable history, graph,
requests and the hosted publication boundary.
