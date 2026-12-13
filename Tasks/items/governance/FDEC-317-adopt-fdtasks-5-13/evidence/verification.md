# Developer-policy adoption verification

- Candidate baseline: published FDEC-317 claim at a1aec96. Policy SHA-256:
  195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
- AC-01 PASS. Compared the FDOS commit's blob bytes using git cat-file,
  SHA-256 and git hash-object. Verified the three manifest digests and local
  link targets from the five updated developer entry points.
- AC-02 PASS for the documentation boundary. git diff --check passed.
  Scoped diff inspection confirmed that accepted task histories, the native
  pin, scripts, hosted workflows and product paths were preserved.
  WindowsPrincipal.IsInRole(Administrator) returned True on the current host.
  The Codex Goal is active. Fresh task context without prior conversation
  remains unverified. Automatic dispatch is outside this correction.
- Native diagnostic: powershell -NoProfile -File
  scripts/validate_tasks/repository.ps1 reports Ambiguous status transition
  on the pre-adoption baseline and the candidate. The published FDEC-029,
  FDEC-030 and FDEC-031 claim bodies use the manual In Progress spelling
  outside the native compatibility table. Native task admission remains
  unavailable on that diagnostic path. This result is not a native PASS.
- Preserved handoff: the FDEC-031 published Codex claim and its readiness
  digest are bound in readiness.json. Revalidate under 5.13 and the published
  D005 exception in an isolated task turn. Do not waive D004 closure.
- Reviewed by the implementing task owner. Existing unrelated local files
  were excluded from publication.
