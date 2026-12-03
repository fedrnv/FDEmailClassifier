# FDEC-255 verification

Source candidate `43e37ab30193f57ba87ab3f2f020b8f583555889`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.

- `powershell -NoProfile -File scripts/validate_tasks/test-python-overlap.ps1`:
  PASS on Windows PowerShell. A clean clone with synthetic D005 Active state
  exercised the actual repository validator and each production admission
  action: claim, dispatch, resume and execute passed for FDEC-032; close
  rejected the unfinished dependency. Direct production-helper negatives
  rejected unapproved task, Epic, close, and absent or altered authority.
  The existing D003/D004 projection remained accepted. No private data was used.
- The first pre-repair clean-clone run failed on the unrelated historical
  FDEC-254 proof binding, before exercising these entry points; see
  `evidence/overlap-progress-v1.md`. FDEC-256 corrected that exact checkout
  identity and its independent clean-clone and negative tests passed. This is
  a changed candidate, not an unchanged retry treated as acceptance.
- The fixture clone was removed. The native validator remains qualified at its
  existing 5.6 level with the exact owner decision recognized, not as a generic
  5.7 scheduler. Original model, privacy, release and review gates remain open.

Next: in a fresh task-scoped turn refresh state, activate D005 under the exact
owner decision and claim FDEC-032, then implement the Python binding using
synthetic fixtures. No real mail, trained weights or CUDA are authorized.
