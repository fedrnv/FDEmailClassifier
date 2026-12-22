# Version policy and changelog

## Version identities

| Surface | Version and compatibility |
| --- | --- |
| FDTasks development ledger | Four integers, MAJOR.RELEASE.EPIC.ITEM. The local publisher alone assigns this tuple after first verified closure. |
| Product and Rust SDK | Product SemVer follows public behavior. Compatible fixes increment patch, compatible features increment minor, and incompatible public changes increment major. The workspace's 0.0.0 is a development placeholder. |
| C ABI and bindings | Negotiate the supported ABI major before using an engine handle. Use the documented struct size and version for compatible extensions. Breaking ABI changes require a new major. C++ and PyO3 retain the native and product compatibility checks of the interfaces they wrap. |
| REST and classification JSON | Version REST routes explicitly and bind them to a documented schema. The current classification schema accepts the exact version string "1". Clients reject unsupported schema versions and incompatible fields. |
| Model artifact | Identify the exact artifact by digest. Verify the manifest, tokenizer, runtime/backend, schema and taxonomy, calibration and provenance before activation. A compatible rebuild can have a different digest. |
| FDUpdate and Windows | Compare update versions as integer tuples when the updater consumes the FDTasks ledger. A SemVer display of that ledger uses MAJOR.RELEASE.EPIC+item.ITEM. Build metadata never orders SemVer. Windows file version components must each fit 0–65535. Product package metadata uses its product release identity. |

A compatibility failure leaves the previously accepted release or model in place.
A release or model publication requires exact artifact authorization, integrity
and licensing checks. Offline verification uses local trusted evidence and
artifacts. A successful allocation grants no permission to ship software,
models or data.

## Allocation

A closing agent publishes one immutable fdtasks-version-request/v1 on the
first verified closure. Reopening and reclosing a work item preserves the
original request. The project validator checks the accepted catalog, parent,
first closure, proof and request evidence. An approved recovery can supply
the effective type for the original request while preserving its raw bytes,
digest and identity.

| Transition | Effect |
| --- | --- |
| First verified Task, Bug or Correction closure | Increment ITEM. |
| First verified development Epic closure | Increment EPIC and reset ITEM. Permanent S001 and S002 stay open. |
| Authorized published release | Increment RELEASE and reset EPIC and ITEM. FDEC-351 admits the exact independently verified GitHub SDK release 493009367. |
| Explicit owner-authorized major change | Select a higher MAJOR and reset RELEASE, EPIC and ITEM. The repository needs a dedicated verified authority path to enable this input. |

Replay follows each request's first publication in Git's first-parent main
history. Within a commit, item requests precede Epic requests, followed by any release
request. First closure time and path break ties between closures. Every event binds the original request file,
raw SHA-256, effective type, verification references and resulting version.
Published events and requests stay immutable. Tasks/version.json and
Tasks/VERSION_HISTORY.md are generated from the ledger. Product release notes
should identify the released version, affected public behavior and any
migration or compatibility change and can reference the ledger changelog.

## Local operator prerequisites

Run PowerShell 5.1 and Git in a clean, full-history, detached worktree. The
authorized fetch and push URL must match. Specify the exact owner-accepted
main commit that introduced the sequence-zero adoption event and its approval
evidence. The accepted baseline must include both matching projections. Use

    powershell -NoProfile -File scripts/version/Publish-Version.ps1 -DisposableCheckout -ExpectedOrigin <url> -AuthorizedGenesis <approved-commit>

The command verifies current main, prepares a commit containing only generated
ledger paths, and pushes through normal fast-forward Git publication. If
another writer advances main, it fetches and replays again, up to three
attempts. It checks readback before reporting publication. An idempotent replay
creates no commit. Restore or dispose of the worktree using normal Git worktree
management after the command. No hosted workflow invokes the allocator.

The production ledger starts at 0.0.0.0. Use the exact main commit that
introduced the [sequence-zero adoption event](../../../Tasks/version-events/00000000-adoption.json).
The [owner's bootstrap decision](../../../Tasks/items/governance/FDEC-341-production-version-ledger/evidence/owner-authorization-v1.json)
authorized processing verified first closures. The [ledger history](../../../Tasks/VERSION_HISTORY.md)
records the allocated versions. The publisher uses
the shared task-record chronology validator and the accepted FDEC-339 recovery. Neither the
upstream allocator's older project-specific baseline nor product placeholder
versions can seed the FDEmailClassifier ledger. The local command does not qualify native 5.13 task dispatch. Major transitions
still require a separate verified authority path.

## Verified GitHub SDK release

FDEC-351 authorizes only the ledger entry for public GitHub release 493009367,
tag `v0.1.0.0`, and the approved FDEC-347 SDK inventory. Run
`New-GitHubReleaseVersionRequest.ps1` in the clean, full-history source checkout
with `curl.exe`. It uses anonymous HTTPS GETs for the release, tag and asset
bytes, and returns the request and receipt paths and exact UTF-8 LF JSON text.
The operator stages both outputs for local repository validation and publishes
them together in one first-parent commit. The allocator matches the release tag
to the next tuple before writing anything. Historic replay checks the original
Git evidence and receipt offline. The release identity has its own request ID,
so the FDEC-347 first task closure remains a separate immutable ledger entry.
