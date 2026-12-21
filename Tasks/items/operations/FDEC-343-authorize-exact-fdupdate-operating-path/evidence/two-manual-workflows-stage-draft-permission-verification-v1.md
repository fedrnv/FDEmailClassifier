# FDEC-343 closed draft SDK staging verification

The owner-approved staging permission and same-owner resumption were
published at `14716ebea52aa933be25493374b6cc9a5dbd8550`. The coordinating
FDEC-343 context independently reviewed and accepted exact tree
`009204cfe6911cd8489e8e05c6ed0bf4fa775cad`, published at
`8752f062af2da1f6e3ac97171c80b9e72aacbb89`. The reviewer did not implement
or edit that tree. The exact workflow SHA-256 is
`213c19b1f6e42744b84292ee2967d5f2a123a72efa04c72d91f5ba2485bf4f55`.
The governing manual policy SHA-256 is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.

| Local verification on the reviewed LF Windows checkout | Result |
| --- | --- |
| `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` | PASS. Canonical 233-record graph, history, requests and hosted publication boundary. |
| `powershell -NoProfile -File docs/release/rollback/test-workflow-policy.ps1` | PASS. Exact staging graph and transitive byte pins, including negative cases. |
| `powershell -NoProfile -File docs/release/fdupdate/Test-ReleaseInputs.ps1 -Scratch local` | PASS. Direct asset identity, ZIP and stage-attempt negative boundaries. |
| `actionlint -shellcheck= .github/workflows/stage-sdk.yml docs/release/fdupdate/fdupdate-release.yml` and `git diff --cached --check` | PASS. |
| Exact staged diff, workflow pin, read-only transport and approval inspection | PASS. The stage job permission is the only YAML change. Its draft-content requests are GETs, the approved operand matches, and the dormant production template is byte-identical. |

The coordinator dispatched GitHub workflow `463145948` on `refs/heads/main`.
[Run 50927706825, attempt 1](https://github.com/fedrnv/FDEmailClassifier/actions/runs/50927706825)
used the reviewed main commit and every step succeeded. The approved input was
draft Release `491985649`, asset `918356921`. Staging retained the original
approved ZIP. The coordinator independently confirmed the Actions metadata and
downloaded the artifact through the authenticated Actions artifact API. The
downloaded ZIP and metadata length and SHA-256 matched the approved identity.

| Staging artifact field | Verified value |
| --- | --- |
| Artifact ID and download | [17491972822](https://github.com/fedrnv/FDEmailClassifier/actions/runs/50927706825/artifacts/17491972822) |
| Name | `fdec-sdk-inputs-1-e25eb6561022a34e07484edf54cfd660d9cf43e7fa8243a0e35d80c6d648e283.zip` |
| Size | 15,608,054 bytes |
| API and downloaded ZIP SHA-256 | `e25eb6561022a34e07484edf54cfd660d9cf43e7fa8243a0e35d80c6d648e283` |
| Retention | Unexpired at operational readback. A later dispatch or rerun needs new exact readback. |

The coordinator also invoked committed `Get-StagedSdkInput` locally under
Windows PowerShell 5 against the authenticated live Actions API. Both the
latest-main fallback and explicit run `50927706825` resolved artifact
`17491972822`, attempt 1, and the same approved name and digest. These were
local consumer lookups. The second workflow remains dormant.

Local disposable verification fixtures were cleaned. Retain the approved
draft and Actions staging artifact as the verified handoff. The hosted
result is operational staging evidence. FDEC-343 remains blocked on the
authorized FDUpdate administrator readback of public `bound_targets` scope,
exact repository, workflow ref, ref, environment, target tuples, server/API,
origin/project/key and supported provenance mode. Exact protected operands,
production runner qualification and independent final activation review remain
subject to the accepted activation contract and separate authorization.
The production workflow has not been installed or dispatched.
