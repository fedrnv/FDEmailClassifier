# FDEC-330 verification

The reviewed source is 255942cd2ef98876db511ddd794150b13c53cd47, tree 06da22174e7b6026c221cd72ac6366fef19444e3, descended directly from
the published recovery claim e3bef89c66516fedf0509d61f5c97ad39445f113. The FDTasks 5.13 policy is
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a. Verification used Windows PowerShell and Git
on the administrator development host. No product, release or allocator ran.

- The original reader rejected the malformed readiness envelope on 1187c62ab0d0601c15d2f6484bbde299ca4fa92f.
  Both administrative fast-forwards reproduced that same known failure.
- Before source publication, scripts/validate_tasks/repository.ps1 passed
  on the exact staged source tree. Readback of the exact published source
  used a clean Git checkout with faithful LF bytes and passed the same
  production validator for 210 records.
- scripts/validate_tasks/test-fdec051-rejected-submissions.ps1 passed.
  It compared all existing projections against predecessor ac9258c31ae83c3be54c732819edb6f1cd76c155,
  checked both rejected originals and the owner's decision, rejected
  changed bytes and mode, a copied malformed event, and absent or altered
  authority, and replayed a fresh readiness/claim pair through ordinary
  validators in a disposable fixture. It removed that fixture.
- On both the exact predecessor and initial recovery candidate, the system
  core.autocrlf=true checkout materialized the historical FDEC-093 artifact
  as CRLF, and the production reader rejected its hash. The artifact has
  committed Git blob 50b328a7cd77f2958c051db2011ee942a0f7d2cd, LF checkout
  SHA-256 7d2e9e0bf2d2e30cd93c21c6b9b507219865575a5fe48a46e90246d82bf833d1
  and observed CRLF SHA-256 23dab9437eaef36cdce26422407ad8925bb128580bf76bd863705d97acf4338b.
  Verification used the exact published LF bytes. Git configuration and
  accepted records retained their existing identities.

Local AC-01 and AC-02 passed. FDEC-051 projects Planned and the evidence
pair grants no claim. The independent objective review is pending.
