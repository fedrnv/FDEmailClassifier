# FDEC-343 GitHub SDK staging and FDUpdate preparation

The exact-base manual scope amendment and exclusive resumption were
published at `b03ca947707010b0e8e545a598bc54fcc1311f89`. The reviewed source
tree `8ecaf7592d5ffd673bb9f13ffbc55c3a10be5f96` was published on main at
`88a4b015df36962fb03a2463f2f99ff992d76f75`. The coordinating FDEC-343
reviewer did not implement or edit that tree. Independent review accepted its
exact workflow and transitively invoked source pins, main-only identities,
least-privilege separation, staged artifact expiry and attempt checks, and
signature-before-secret ordering. The bound lifecycle SHA-256 is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
The bound repository rules SHA-256 is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

## Local verification

| Command | Result |
| --- | --- |
| `powershell -NoProfile -File docs/release/fdupdate/Test-ReleaseInputs.ps1 -Scratch local` | PASS. Synthetic draft and archive identity, ZIP inventory, HTTPS limits, explicit/latest stage selection, and rejection of the wrong attempt, branch, status, digest, expired or ambiguous artifact. |
| `powershell -NoProfile -File docs/release/rollback/test-workflow-policy.ps1` | PASS. Historical, stage-only and staged-publication fixture inventories and exact transitive byte pins, including altered input and missing index cases. |
| `python -B scripts/fdupdate/test_publication.py --upstream <FDUpdate-checkout> local <Windows FDEC-051 verifier>` | PASS. Existing signed SDK, CLI, server and admitted-model fixtures using synthetic approvals and the pinned FDUpdate backend through mocked HTTPS. |
| `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` | PASS. 233 records, immutable history, canonical graph, requests and hosted publication boundary. |
| `actionlint -shellcheck= .github/workflows/stage-sdk.yml docs/release/fdupdate/fdupdate-release.yml` | PASS with locally downloaded, GitHub-digest-verified actionlint v1.7.12. |
| `git diff --cached --check` | PASS on the exact independently reviewed tree. |

Fixtures ran in an isolated LF Windows worktree and cleaned their temporary
inputs. The digest-verified local linter cache and previous verifier evidence
remain available. Neither hosted acceptance suites nor production calls ran.

## Hosted staging readback

The coordinator's authorized local GitHub credential read the same-repository
draft Release `491985649` and recovered asset `918356921` as an HTTPS binary.
The ZIP contains the Linux x86_64 SDK archive
`fdemailclassifier-sdk-0.1.0-linux-x86_64.tar.gz`. The ZIP was
15,608,054 bytes with SHA-256
`e25eb6561022a34e07484edf54cfd660d9cf43e7fa8243a0e35d80c6d648e283`.
That local credential is distinct from the hosted job's integration token.

GitHub installed the staging workflow at `stage-sdk.yml` (workflow ID
`463145948`). The authorized manual staging
[run 50922964612, attempt 1](https://github.com/fedrnv/FDEmailClassifier/actions/runs/50922964612)
ran on `main` at the exact reviewed source. The
[job 157196052393](https://github.com/fedrnv/FDEmailClassifier/actions/runs/50922964612/job/157196052393)
checked out the code successfully. Its first GitHub draft Release metadata
GET failed with HTTP 403, `Resource not accessible by integration`, under
the declared contents-read token. The ZIP download, artifact upload and
summary steps did not run. The Actions artifacts API returned zero
artifacts for the run. There is no staged artifact link to hand off or
refresh. Preserve the authorized draft asset.

## Restart boundary

Resume hosted staging when the owner authorizes a GitHub ingress that the
staging workflow can read under an accepted permission boundary. Verify
the exact same approved ZIP, then revalidate and independently review any
changed graph before another staging dispatch. The existing run is immutable
failure evidence and confirms no artifact was produced.

The FDUpdate publication template remains dormant. Live exact-bound
administrator settings, the approved filename-bearing public artifact URL,
reviewed production release inputs, activation review and separate activation
and issuance authority remain required. No FDUpdate workflow was installed or
dispatched. No SDK was issued.
