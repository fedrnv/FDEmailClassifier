# FDEC-339 local verification

The checked source tree is `a56bc1e52fdc4a3ff1cae79b0a73486b760b4d2e`
before this verification record. The exclusive claim and immutable authority
are at `945153e69dd53fed0cc45b6d4fe43489f1314095`. The authority SHA-256 is
`517d5e187dd4c32df8e05e26609e37ac12cf23b6f84b2afe3a74892fc0e2f182`.
Windows 10.0.26100, Windows PowerShell 5.1.26100.33648 and Git
2.45.1.windows.1 were used in managed LF Git worktrees. Windows Administrator
rights were verified at claim.

Manual FDTasks 5.13 policy SHA-256 is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
The native 5.6 baseline SHA-256 is
`ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403`.
Repository rules SHA-256 is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

## AC-01

`powershell -NoProfile -File scripts/validate_tasks/repository.ps1`
exited 0 on the final staged source and reported 221 records, immutable
history, graph, requests and hosted publication boundary. The full invocation
of `test-chronology.ps1` compared both actual repository readers against the
exact claim snapshot and passed catalog size, status, dependency, membership,
effective state path order and closure-history equality. A separate path-set
comparison found the final recursive matcher selects exactly the same 2,852
accepted catalog paths. The original eight events and their path-specific
definitions are exactly bound to their original first-parent publications,
Git modes, blob identities and raw SHA-256. The retired FDEC-073 stream is
checked against its own definition.

## AC-02

`powershell -NoProfile -File scripts/validate_tasks/test-chronology.ps1 -SkipProjection`
exited 0 after the already-passed projection comparison. The verification
covered missing and raw-altered authority, altered definitions, changed index
mode, copied events, invalid calendar and noncanonical UTC, prospective
readiness dated after trusted UTC, accepted future-stream waiting, exact
second equality, 120-second tolerance, parent and same-stream ordering,
missing evidence timestamps, a staged backdate, and staged bytes masked by
different checkout bytes. A separately submitted nested task definition
with a backdated timestamp also rejected through `Assert-TaskChronology`.

The test authenticated earlier history using the current tracked reader and
the separately published owner decision. An earlier target with a newly
copied backdated record rejected. A synthetic merge carrying the original
source only in its second-parent history rejected. The native admission
entrypoint still stopped at its existing `Accepted baseline changed or
missing: DEVELOPMENT.md` qualification boundary. No native route was enabled.

The diagnostic full run initially stopped at that existing native pin when
the fixture expected a chronology diagnostic. The native assertion was
corrected. A later fixture run confirmed that the explicit staged blob
comparison rejects changed checkout bytes even when Git's stat-based diff
does not report them. The expectation was updated to accept both index
mismatch diagnostics. The projection had already passed against the same
source behavior. The final focused run passed the affected checks. The first
diagnostic also exposed an overbroad test cleanup call for an absent synthetic
task directory. The cleanup was corrected and the clean diagnostic checkout
was removed using normal Git worktree removal. Final verification fixtures
were removed using the same managed cleanup.

PowerShell parsing and staged whitespace checks also passed. The owner
recovery and FDEC-055 checkpoint remain separate published evidence. A bounded
independent review of the exact source publication is required for closure.
