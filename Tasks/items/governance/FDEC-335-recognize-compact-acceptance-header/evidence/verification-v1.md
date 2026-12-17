# FDEC-335 focused verification

Source `94ddbf98265e7ddf2a621051255d4b5806929cf1`, published exclusive claim `dedc7843dba63553449a5808c1a21ae07f7528b9`. Applied the existing
manual FDTasks 5.13 developer policy. Historical native admission still rejects
its DEVELOPMENT.md baseline. This correction changes the acceptance reader,
with no change to admission qualification or the four accepted task files.

AC-01 and AC-02 passed on Windows PowerShell with
`powershell -NoProfile -File scripts/validate_tasks/test-compact-acceptance-header.ps1`.
The focused suite read the four published compact tables and checked their
criterion text and digests, the standard header, malformed header, column
count, duplicate criteria and wrong matrix digest. The test cleaned its
owned temporary fixture. `git diff --check` passed on the code candidate.
