# FDEC-343 direct SDK asset recovery

The append-only resumption was published at
`675cd3b6cfdbb13d66dcdd237e7cdc8bd34d20d2`. Independent review by the
coordinating FDEC-343 context accepted the exact source tree
`6e87ab0619fac0ecb7484e278bd2a50938b43e2d`, published on main at
`a93b3f78686a6e6ea4207f4e8985f30054dd0c63`. The reviewer did not implement
or edit the tree. The correction pins the previously verified draft asset
in the reviewed SDK staging input and uses the direct asset metadata endpoint.
The workflow still declares contents-read. The dormant publication template
and its protected ZIP digest and detached-signature checks are byte-identical
to the previously reviewed template.

| Check | Result |
| --- | --- |
| `powershell -NoProfile -File docs/release/fdupdate/Test-ReleaseInputs.ps1 -Scratch local` | PASS, fixed asset API route and exact reviewed identity, ZIP and stage-attempt negatives. |
| `powershell -NoProfile -File docs/release/rollback/test-workflow-policy.ps1` | PASS, exact stage workflow, staging operand and transitive byte pins. |
| `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` | PASS, 233 records, immutable history, canonical graph, requests and hosted publication boundary. |
| `actionlint -shellcheck= .github/workflows/stage-sdk.yml docs/release/fdupdate/fdupdate-release.yml` and `git diff --cached --check` | PASS. |

The coordinator confirmed direct asset metadata against the reviewed record
using the authorized local credential. The authorized hosted staging
[run 50924321069, attempt 1](https://github.com/fedrnv/FDEmailClassifier/actions/runs/50924321069)
used the exact main source. The
[job 157200569663](https://github.com/fedrnv/FDEmailClassifier/actions/runs/50924321069/job/157200569663)
received HTTP 403 `Resource not accessible by integration` on
`GET /repos/fedrnv/FDEmailClassifier/releases/assets/918356921` using the
contents-read integration token. The binary GET, artifact upload and summary
were not reached. The workflow run's Actions API reported zero artifacts.
There is no staging link for the second workflow. Local fixture scratch was
cleaned; retain the reviewed draft asset and previous evidence.

Resume when the owner authorizes a GitHub ingress accessible to the staging
runner. Qualify, verify and independently review the exact ingress before
dispatch. The FDUpdate production activation and issuance gates remain
pending. The production workflow has not been installed or dispatched.
