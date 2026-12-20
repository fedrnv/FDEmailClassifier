# FDEC-340 focused local verification

Claim 0b5e5947d5ccb34d4c110f78dfa296399dc7cbfb. Exact source-only staged Git tree 69b5344ae38805a9b3eb3fb3c3dcac9e043d8fc6.
FDTasks 5.13 policy 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a and repository rules d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
Windows PowerShell 5.1.26100.33648, git version 2.45.1.windows.1, elevated local developer session and
a fresh LF linked checkout within the project's ignored local/ worktree area.

- PASS powershell -NoProfile -File scripts/Test-LocalVerification.ps1.
  Offline native children exited 0, 29 and 37 as expected and their output
  passed through. The parent environment and working directory were restored.
  Independent scratch paths were direct ignored children of fixture local/.
  Cleanup removed nested synthetic Cargo outputs and an explicitly read-only
  loose Git object. A child that removed its own directory first preserved its
  exit code.
- PASS the same script's ownership cases. An unignored or junction local/
  prevented child launch. A nested junction and a dangling scratch junction
  produced cleanup errors without affecting adjacent sentinels. An ordinary
  replacement directory at the scratch path was preserved. The test only
  unlinked the junctions it created in its own fixture lifetime.
- PASS git diff --cached --check. The outer fixture lifetime exited cleanly.
  Read-only inspection confirmed that the new checkout's local/ contained
  no retained scratch entries after the focused run.

The initial development run found Windows path length pressure in the nested
Git fixture and a PowerShell exit-code scoping error. The fixture path was
shortened and the exit-code handling corrected before the final candidate
passed. No Cargo build, network operation or production workflow was part of
the focused command. Existing worktrees and previously denied paths received
no mutation.
