# FDEC-326 verification

Source 03a457fe0ad044b37d307180dbe0a267bda5ba3f, tree 05f2cead7846f2245bf7387a96a6bca740ca00ec.
Claim b17da043b0301461d8e68a13329c57f050c4fa80.
FDTasks 5.13 policy SHA-256 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
Repository rules SHA-256 d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
Local Windows PowerShell 5.1.26100.33648 and git version 2.45.1.windows.1.

| Criterion | Local command | Result |
| --- | --- | --- |
| AC-01 | powershell -NoProfile -File scripts/validate_tasks/repository.ps1 | PASS. Exact detached Git candidate validated 206 records before publication. Clean published source replay reproduced the result and FDEC-325 projected InProgress. |
| AC-01, AC-02 | powershell -NoProfile -File scripts/validate_tasks/test-relationship-event-compatibility.ps1 | PASS. The accepted FDEC-093 event remains exact. Its edge enters the historical snapshot at the event timestamp, and the final snapshot agrees with current projection. Ordinary dependency and membership additions still project. The legacy reader fails on the accepted event. Duplicate, alternate malformed, changed working bytes, tampered or absent accepted baseline, and exact copies without accepted ancestry reject. |
| AC-02 | powershell -NoProfile -File scripts/validate_tasks/test-dependency-record-compatibility.ps1 | PASS. The prior exact-definition exception and its negative cases still pass. |
| AC-01, AC-02 | git diff --cached --check and scoped source inspection | PASS. The original blob 8cfcfb52c580a270dfebce4ec6a8a788e8e6a1c6 remains in the same path and its canonical digest is b079c424bed66ea754b2fa1e71821d1c7c515d80c32a7fca38b666ee50df158b. |

The initial focused fixture run exposed a test-harness variable collision with
repository replay. The corrected fixture passes with the same production
reader changes. The separate synthetic test-epic-closure.ps1 fixture fails
because it lacks the FDEC-102 adoption evidence expected by its validator.
That failure reproduces on the unmodified claim baseline. The focused
fixture exercises Epic-Snapshot directly against actual accepted Git records.

The focused fixtures removed their disposable worktrees. FDEC-325's staged
workspace and interruption checkpoint remain with their current owner.
This result is scoped implementation verification. Any separate objective
review remains with the coordinator. The first-closure request awaits the
qualified local allocator.
