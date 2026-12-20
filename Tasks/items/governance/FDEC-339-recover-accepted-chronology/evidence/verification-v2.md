# FDEC-339 verification after independent finding

The checked source tree is `bea7c3a1683395e65a2e33fa1f0320db02cb2ffe`
before this verification record. It succeeds source
`70af03d19dcb286a620a78ec44cad6471ff629bf`. The claim, owner recovery,
policy identities, environment and original projection evidence are bound
in `verification-v1.md`.

Independent review reproduced a new fractional-UTC event in a local
descendant of the historical `ac9258c31ae83c3be54c732819edb6f1cd76c155`
snapshot. The first source rejected the event before its local commit and
accepted it afterward. The revised check requires the exact Git path,
mode and blob in the fixed authoritative pre-recovery tree
`17a010b2b8d0f390a6c98777110a008311e21773`, the target's newest common
published first-parent snapshot, and target HEAD. For records using legacy
syntax it also verifies the stage-0 Git index entry and the checkout blob.

`powershell -NoProfile -File scripts/validate_tasks/repository.ps1`
exited 0 on the final staged source and reported 221 records with the same
repository boundaries. PowerShell parsing and staged whitespace checks passed.

`powershell -NoProfile -File scripts/validate_tasks/test-chronology.ps1 -SkipProjection`
passed the existing focused chronology cases and the new historical-fork
cases. A newly committed fractional event, a mode change committed to a
quoted legacy event, and a working mutation hidden from the ordinary Git
diff with `assume-unchanged` each rejected. The exact accepted older replay
and the native qualification boundary remained as previously verified.

The final common-history delta was checked separately using
`Assert-TaskChronology -Root <managed-checkout> -ExpectedHead <published-sha> -UtcNow 2026-12-20T13:00:00Z`.
An LF worktree at the actual first-parent predecessor of the FDEC-102
membership event, `bcf95fe6a7bde525f0a4ba44d99e62fc9b527cdd`, passed
with its original legacy records. The same worktree rejected a synthetic
commit adding the byte-identical FDEC-102 membership event before its own
first-parent publication. The checked outcome was
`Invalid task chronology timestamp` for that event. The focused run and
direct lineage probe used the original pinned owner recovery and managed
Git worktrees. Both owned fixture worktrees were removed normally.

The task remains in progress pending independent review of the revised
published source.
