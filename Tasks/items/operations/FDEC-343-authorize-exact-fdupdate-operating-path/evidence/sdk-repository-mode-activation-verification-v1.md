# FDEC-343 SDK repository-mode activation

Authoritative GitHub main returned the separately authorized installation
commit `428f31b53f108d168ed1d5ced1a536f36271225d`. Its tree `06faef611b45e4ed81adb5ec9d2ee3861945c95c`
matches the candidate accepted by the independent objective coordinator.
The coordinator inspected the exact staged tree and deployed administrator
and GitHub environment readbacks. The coordinator did not implement the
activation candidate. The owner authorized configuration and first SDK
publication via the GitHub-hosted Ubuntu runner. GitHub Actions readback
identified active workflow 463529246 at .github/workflows/publish.yml.

The deployed public FDUpdate repository `fdemailclassifier` uses
`repository` publication access at `https://update.fedrv.de`. The
`validation-release-key` publishing key is active, target
`fdemailclassifier/sdk/linux/x86_64` is allowed, server workflow binding
is absent, and mandatory artifact attestation is disabled. The operator
authorized this exact SDK route under that policy. The public project
endpoint returned HTTP 200. The named artifact was not yet published.
The protected GitHub environment `fdupdate-release` (ID 31625923372) has
one deployment branch policy for `main`, no required GitHub deployment
reviewers, and the environment publishing secret name is present. The
protected destination, release key ID and ZIP digest matched. The
exact checkout and manifest approval variables were absent at activation.
The coordinator owns their setup and readback at FDEC-344 dispatch.

| Local verification on the reviewed release source | Outcome |
| --- | --- |
| `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` | PASS. Canonical published task graph and workflow boundary. |
| `powershell -NoProfile -File docs/release/rollback/test-workflow-policy.ps1` | PASS. Exact graph and negative cases. |
| `powershell -NoProfile -File docs/release/fdupdate/Test-ReleaseInputs.ps1 -Scratch local` | PASS. Release inputs and negative boundaries. |
| `git diff --cached --check` plus `actionlint -shellcheck= .github/workflows/publish.yml` and inspection of the workflow, ZIP readers, stage script and pinned helper graph | PASS. Exact manual repository, ref, workflow, approved checkout and manifest checks precede detached signature and artifact verification. The existing pinned publisher uses OIDC and then sends the plan and artifact only. The publishing secret is exposed only to the publisher step. No task acceptance steps are reachable. |

The SDK 0.1.0 approval manifest SHA-256 is
`311ff57876a3f2b8939f151bc8a736fff3b4d8cf46e8d020bcfef10912ba5712`.
Installed workflow SHA-256 is
`2f772a12f0f48b240076ab76d611dc53dad025d7f75c090c7bbb03f18f99d7d9`.
The SDK archive is 14,755,930 bytes, SHA-256
`bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311`.
Its signed input ZIP is SHA-256
`e25eb6561022a34e07484edf54cfd660d9cf43e7fa8243a0e35d80c6d648e283`.
The same-repository staging run 50927706825 attempt 1 retained artifact
17491972822. The independently reviewed runner evidence identifies
GitHub runner 2.338.2 and image ubuntu24/20261129.29 for ubuntu-24.04 with
PowerShell at /usr/bin/pwsh. The held exact ZIP and referenced published
stage evidence record verified staging. The exact-input offline
rehearsal verified the signature and one-target plan on an isolated
workspace. The production job uses a single-use VM, a fresh extraction
directory with cleanup, and a disposable staging directory. Its first
live execution and receipt verification belong to FDEC-344.

FDEC-343 installed the route and did not dispatch it. Staging evidence,
the draft asset, and the verified Actions artifact remain required
release handoff inputs and are preserved. Previously retained worktrees
and evidence remain outside cleanup authority. The disposable focused
test fixture directories were removed by the harnesses.

Repository rules SHA-256 `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
Lifecycle SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
