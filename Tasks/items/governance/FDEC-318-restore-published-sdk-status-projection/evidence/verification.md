# FDEC-318 verification

The source is 2be5dff35ecb444fd1203dfc3564a0481073a97a, tree a507f42084aa362de2cbcd291729687251a06de4.
The exclusive claim is c448acd5a320cfc13cf9275f6dbf186047e69e45.
The FDTasks 5.13 developer policy SHA-256 is 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
The exact repository rules SHA-256 is d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
Tests ran locally with Windows PowerShell 5.1.26100.33648 and Git 2.45.1.windows.1.

| Criterion | Local command | Result |
| --- | --- | --- |
| AC-01 | powershell -NoProfile -File scripts/validate_tasks/repository.ps1 | PASS. The baseline at b1e34b1b294878b042b36914c252e9da070d27f4 failed with Ambiguous status transition. The candidate validated all 198 records. |
| AC-01 | & ./scripts/validate_tasks/repository.ps1 -AsObject, inspect FDEC-029, FDEC-030 and FDEC-031 | PASS. All three statuses are Blocked. FDEC-022 and FDEC-087 also project Blocked, and FDEC-318 projected InProgress before closure. |
| AC-02 | powershell -NoProfile -File scripts/validate_tasks/test-sdk-status-compatibility.ps1 | PASS. The exact accepted SDK and legacy streams project. A new status event using the same manual spelling, changed checkout content, a changed HEAD blob with original checkout content, and a missing HEAD path with original checkout content all reject in the disposable Git fixture. |
| AC-01 and AC-02 | git diff --check and inspect the scoped source diff and original paths | PASS. The reader adds five exact HEAD blob and checkout SHA-256 identities, then uses the existing in-memory status spelling adapter. The accepted event bytes and owner decisions are unchanged. |

The initial focused test asserted the older FDEC-022 InProgress state. Its later
published status event establishes Blocked. The corrected test pins the accepted
ledger revision and passed. Git worktree readback confirmed fixture cleanup.

Native admission still stops at the AGENTS.md identity in the native 5.6 pin,
before repository projection. The manual developer-policy and native
qualification identities stay as published. The FDEC-087 restart condition and
owner are recorded in the existing checkpoint bound by the claim readiness.
The first-closure request awaits the repository's version allocator.
