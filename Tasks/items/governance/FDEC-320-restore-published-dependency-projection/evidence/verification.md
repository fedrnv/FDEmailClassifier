# FDEC-320 verification

The published source is 56ae00d9b20e88b50ca91880c2a0d779578ce496, tree 756e7e553e89c1e50acc00d08f4453f2da9501cb.
The exclusive claim is 9df49f0ed0e6e893dc664ba7b134ad740b5b6adb.
The FDTasks 5.13 developer policy SHA-256 is 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
The repository rules SHA-256 is d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
Checks ran locally with Windows PowerShell 5.1.26100.33648 and git version 2.45.1.windows.1.

| Criterion | Local command | Result |
| --- | --- | --- |
| AC-01 | powershell -NoProfile -File scripts/validate_tasks/repository.ps1 | PASS. The baseline at 11575989f330d3786420d6aaa6e0aa3407777237 failed with Unsupported dependency list. The candidate validated all 200 records. |
| AC-01 | & ./scripts/validate_tasks/repository.ps1 -AsObject, inspect FDEC-319 and its dependencies | PASS. FDEC-319 is Planned and depends on FDEC-317 followed by FDEC-318. Both prerequisites project Done. FDEC-320 was InProgress before closure, and FDEC-087 remained Blocked. |
| AC-01 | git rev-parse on HEAD's FDEC-319 TASK.md path and Get-IdentityHash on the definition | PASS. Git blob 206b7f01059c38e6b750a044db0c8a5c3955815d and canonical SHA-256 95a0bd0f4e993a61dbbfa0f672a80683402b19ad343b0cd3f8a03b757fe975fe match; the quoted list is still in the accepted definition. |
| AC-02 | powershell -NoProfile -File scripts/validate_tasks/test-dependency-record-compatibility.ps1 | PASS. An alternate record with quoted dependencies, changed checkout content, changed HEAD with original checkout bytes, missing HEAD path, and exact bytes untracked or committed without the accepted ancestry all reject. |
| AC-02 | powershell -NoProfile -File scripts/validate_tasks/test-sdk-status-compatibility.ps1 | PASS. The accepted SDK and legacy projection and its existing negative cases pass at the pinned predecessor. |
| AC-02 | powershell -NoProfile -File scripts/validate_tasks/admission.ps1 | Expected rejection. Native admission fails closed with Accepted baseline changed or missing: AGENTS.md. |
| AC-01 and AC-02 | git diff --check and inspect the scoped source diff | PASS. The implementer reviewed the exact publication ancestry, path, Git blob and canonical digest guards and the in-memory dependency translation. |

The focused fixtures removed their disposable Git worktrees. This is the
implementer's focused review. Independent review of the larger objective is
outside this item's verification. The existing FDEC-087 restart condition and
owner remain bound by the claim readiness. A separate FDEC-319 correction
owns the native baseline failure. The first-closure request awaits allocation.
