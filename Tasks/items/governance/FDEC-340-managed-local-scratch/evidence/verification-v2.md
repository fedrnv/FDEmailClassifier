# FDEC-340 ignore boundary verification

Independent review of published source 1221026a189832ab83933f00a03f484f3e00d4e7 found that a rule ignoring only
the generated leaf could pass while the local/ directory remained unignored.
The reviewer was a fresh Codex task context independent of implementation and
reported ChangesRequested for that candidate.

The successor source-only staged Git tree is 25a369aa3701159a7a1b9553ad329ce580cd8692. The runner now
requires a positive Git ignore result for both local/ itself and the exact
generated leaf. The fixture confirms rejection before launch for no matching
rule, a leaf-only rule and an explicit parent negation. A later positive
parent rule admits the ordinary fixtures. The existing reparse, replacement,
exit, output, restoration and cleanup checks pass on the same candidate.

PASS powershell -NoProfile -File scripts/Test-LocalVerification.ps1 on the
same Windows PowerShell, Git, LF worktree and bound policy as verification-v1.md.
PASS git diff --cached --check. No verification scratch entries remained in
the task checkout's local/ after the run. The item needs a fresh verdict
covering the published successor before closure.
