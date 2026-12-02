# FDEC-252 compatibility verification

Candidate base: `7022b475276dbaddc3fa2643de0ac68261e06e2a`. The focused
source diff for `scripts/validate_tasks/` had SHA-256
`0c5f7fd98587254691ca1020a8fe3c291b397906c443c1aca3c0d09d1f0628b9`;
the test script `verify-status-compatibility.ps1` had SHA-256
`3f7191008e6ecb86c35d6620a795985c3b409cb362794bd7c2b918f8811e975d`.
Developer rule 5.7 is bound by the accepted readiness record. The existing
native validator's lifecycle qualification is not changed.

On the Windows development host, run:

```powershell
powershell -NoProfile -File Tasks/items/governance/FDEC-252-preserve-published-status-transitions/evidence/verify-status-compatibility.ps1
```

Result: PASS. The actual repository projection retained FDEC-022 and FDEC-252
as InProgress and FDEC-102 as Done. The test rejected injected altered status
and overlap identities, another or a third concurrent Epic, an absent Git
HEAD, and an unrecognized status event through the actual validator. The
unrecognized event was a uniquely created, task-owned file and was deleted by
its exact path in `finally`; accepted event and exception files were never
modified. `git diff --check` also passed.

The first no-HEAD negative attempt revealed Windows PowerShell converted Git's
expected diagnostic to a terminating error. The helper now treats an absent
object as a negative result, and the complete test above passed after that fix.

The owner exception is recognized only for the exact published D003/D004 pair
and identity-bound exception event. Native admission checks are not relaxed:
this is repository projection compatibility, not authorization for a model,
real mail, release, deployment or general 5.7 scheduler activation. The
previously interrupted FDEC-022 task must be resumed after this correction.
