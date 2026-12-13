# FDEC-321 verification

Published source cfeac074fe96e8b08e05d53080b428babd49d358, tree 036d56ec078414f007fe8db4a6cc95c48d0782be.
Exclusive claim 3bee35dafa3b3aec22a74726741e471d40a88486.
FDTasks 5.13 developer policy SHA-256 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
Repository rules SHA-256 d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
Windows PowerShell 5.1.26100.33648 and Git 2.45.1.windows.1.

| Criterion | Local command | Result |
| --- | --- | --- |
| AC-01 | powershell -NoProfile -File scripts/validate_tasks/repository.ps1 | PASS, 201 records on the candidate. At the original d6ca752 base this command failed with Missing or escaping verification reference. |
| AC-01 and AC-02 | powershell -NoProfile -File scripts/validate_tasks/test-review-request-compatibility.ps1 | PASS. The production reader projects the exact original first Done review. Tampering with any of four working identities, committed replacement with original working bytes, committed removal, exact untracked and unpublished copies, and unrelated result and self-proof references all reject. |
| AC-02 | powershell -NoProfile -File scripts/validate_tasks/test-request-recovery.ps1 | Supplemental historical fixture fails before request handling at the missing pinned FDEC-102 adoption proof. Same error reproduced in a disposable checkout of 3bee35d. The actual candidate repository validation includes the existing published recovery records. |
| Boundary | powershell -NoProfile -File scripts/validate_tasks/admission.ps1 | PASS, immutable baseline and dispatch admission inputs. This is the default check. Native 5.13 activation remains false. |
| Scope | git diff --cached --check and inspect the scoped source diff and historical paths | PASS. Source requires the pinned publication ancestor, regular-file HEAD blobs, canonical SHA-256 digests, the first Done proof binding, and the accepted R001 result identity. Published FDEC-021 request, review and evidence paths are byte-stable in Git. |

The focused and supplemental disposable worktrees were removed. The unrelated
untracked workspace paths were preserved. This evidence records the
implementation checks for FDEC-321. The first-closure request awaits allocation.
