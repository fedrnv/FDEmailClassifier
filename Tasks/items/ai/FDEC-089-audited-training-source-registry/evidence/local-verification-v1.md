# FDEC-089 source registry verification

Published claim: 6880a177dc0e8bc204d79ea60ca104960f37fa11. Tested Git index tree: 92cdd383387b45fc79cf6932f404f1e0a4a60fb9.
Manual FDTasks 5.13 policy SHA-256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
Environment: elevated Windows, Windows PowerShell 5.1.26100.33648, and
Python 3.13.17. The source manifest binds the historical FDEC-008 and
Sinabis audit evidence plus the approved project commercial-use policy.

## AC-01 and scope amendment

- PASS: `python -B training/datasets/source_registry.py` read the reviewed
  production catalog and reported `insufficient_data`, five excluded revisions
  and zero admitted artifacts. The exact triage seed retains only its previously
  audited specialist training/evaluation use.
- PASS: `python -B -m unittest discover -s training/datasets -p test_source_registry.py`
  ran six real CLI tests. A metadata-only synthetic descriptor with separate
  affirmative decisions admitted alongside denied, missing and pending controls.
  A fully allowed fixture lacking the artifact hash was excluded. The tests
  used isolated temporary directories, invented repository and file identifiers,
  a repeated fake revision/digest, and no dataset payloads.

## AC-02

- PASS: the CLI tests covered unknown sources, revision/path/digest mismatch,
  duplicate request, corrupted evidence and malformed selection. Tests scanned
  stdout/stderr for a supplied private sentinel and excluded artifact names.
  An altered audit caused exit 2 with no plan. An unknown optional source did
  not block the valid synthetic fixture.
- PASS: `powershell -NoProfile -File training/datasets/test-allowlist.ps1`
  rechecked the legacy specialist seed positive path and its negative rights and
  evidence boundaries. No new products, targets, purposes or rights were granted.
- PASS: `git diff --cached --check` for the staged source candidate.

Test-owned temporary directories were removed. The source planner creates no
dataset payloads, training runs, models, benchmark, or external publication.
No real-world quality claim or new rights grant was evaluated. The D011 gate
and independent review remain separate tasks.
