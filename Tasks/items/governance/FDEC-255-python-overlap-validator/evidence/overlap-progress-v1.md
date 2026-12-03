# FDEC-255 overlap compatibility checkpoint

The owner-authorized FDEC-032 scheduling decision is published in
`Tasks/epics/FDEC-EPIC-D005/events/20261203T002500000Z-codex-owner-python-overlap.md`,
SHA-256 `f5d82c72d96aefb2027ab24550e34f137019975b9fbe8846bd9c00405892beb3`.
The candidate changes only the native 5.6 repository overlap projection and the
FDEC-032 claim/dispatch/resume/execute admission decision; closure and other
work do not receive the exception. Candidate blobs for `developer-adoption.ps1`,
`admission.ps1`, and `test-python-overlap.ps1` are respectively
`c6d93cb359ed600f95cb2c130555e3bfbe521c95`,
`73374964180cefb0e4a84ff982fcae367f5ad03c`, and
`5bb22ba1652357d9ae0c96658455f16ef9159d3a`.

Windows PowerShell synthetic helper checks passed for the exact authorized
set and actions and rejected modified/missing authority, unrelated Epic/task
and closure. The independent clean-clone entry-point test failed before it
could exercise those entry points: repository validation rejected the accepted
FDEC-254 closure proof identity. In the original worktree that proof contains
mixed line endings; its accepted event binds raw SHA-256
`58bbccc44e7c1e0a8bc3e03f1ece79f2542543fd0c3ecae71f5fd4d8fd5ae30a`, while
the checkout-normalized canonical SHA-256 is
`f67130f7308a6aa8c95c9e09fdb950a1b14006471a1b821973c0852dcd25db02`.
Git normalizes the committed file to LF, so a fresh clone cannot reproduce the
raw binding. No accepted record was changed. The test-owned clone was removed.

`git diff --check` and a correctly initialized PowerShell parser check passed.
An earlier parser command had uninitialized reference variables and erroneously
printed PASS despite PowerShell errors; that output is not treated as evidence.
The exact candidate remains unaccepted: its clean-clone entry-point checks and
native closure admission remain outstanding.

Next in a fresh task-scoped turn: repair the exact FDEC-254 checkout identity
through an independently bounded S001 compatibility correction without rewriting
accepted history. Resume FDEC-255 after the correction, rerun affected entry-point
checks on a genuinely clean clone, and close only with actual verification.
FDEC-032 remains Planned and unclaimed; D005 remains Planned. No model, real
mail, CUDA, deployment or release authority has been granted by this checkpoint.
