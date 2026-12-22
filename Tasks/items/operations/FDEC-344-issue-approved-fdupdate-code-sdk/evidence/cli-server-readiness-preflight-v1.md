# FDEC-344 CLI and server release preflight

Read-only review on 2026-12-22 used authoritative main
`53c117f8662e01b9327dd267e4dedf0bcc7e4712` and tree
`e798cf68614c5bd5b9db23ee4d9cedeca984bd12`. FDTasks policy SHA-256
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`
and repository rules SHA-256
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`
are unchanged from SDK issuance. FDEC-344 remains Blocked for the remaining
packages. The [verified SDK 0.1.0 issuance](sdk-0.1.0-public-issuance-v1.md)
and its exact release approval apply to the binary SDK only.

| Package | Source and retained-input findings |
| --- | --- |
| CLI | The root Cargo workspace defines core, FFI, server and a Rust SDK example. No standalone product classification CLI or approved CLI release archive was found in the reviewed tree and retained release evidence. `examples/http` is a separately built advisory loopback client example for a configured embedding host. The server command, SDK sample, build generators and benchmark commands have other purposes. |
| Server | `crates/server` builds `fdemailclassifier-server`. The current standalone `--listen` command supplies `None` to `serve`. It serves metadata and returns HTTP 503 `classification_unavailable` for classification. The documented embedding path supplies an admitted SDK classifier, authorization callback and bearer. The Linux/amd64 Docker recipe packages the standalone service, defaults to numeric loopback and uses a local development tag. The Cargo workspace version is development metadata `0.0.0`, and the repository has no approved server release archive, version, digest or destination tuple for this task. |

D006 [independent acceptance](../../../../epics/FDEC-EPIC-D006/reviews/R001/RESULT.md)
and [closure](../../../../epics/FDEC-EPIC-D006/evidence/closure-R001.json)
bound the optional REST v1 service, advisory client and local deployment to
candidate `4dee04f7b21a8b66e21568268ff47684a38c9160`. The gate covers
configured classification through synthetic loopback fixtures, standalone
HTTP 503, and Linux/amd64 image save/reload, notices and Compose smoke.
Current `crates/server/src/main.rs`, `docs/api/rest-api-v1.md` and
`deploy/smoke.sh` corroborate the standalone limit. That historical gate
does not qualify bytes for the remaining FDUpdate releases.

Review of `scripts/build/package.ps1`, `scripts/package/`,
`deploy/build.sh`, the Cargo manifests and retained release file inventory
found SDK/native bindings/wheel development packaging and a local container
build recipe. Retained FDEC-343 candidate archives and the signed input ZIP
belong to the SDK; no separately cleared CLI or server release bundle was
identified. No candidate was built during this preflight.

The installed `.github/workflows/publish.yml` takes the SDK Actions
artifact path only for target `sdk`. For `cli` and `server` it rejects
`staging_run_id` and runs `Save-ReleaseInputs`. This requires an exact
direct HTTPS `.zip` URL on the protected approved origin, an unauthenticated
HTTP 200 without redirects or query parameters, and the protected raw ZIP
SHA-256. The ZIP must contain the exact artifact plus pinned publisher,
verifier, public key, signed manifest and detached signature.
The current approved release manifest is for SDK. The FDEC-343 operator
readback confirms the SDK tuple and deployed repository mode, which permits
valid repository targets. The published FDEC-343 scope amendment confines the
project's repository-mode exception and release authority to the exact SDK.
This review found no approved non-SDK ZIP URL/digest or renewed FDUpdate
target, policy and release authority.
The approved public download URL identifies the final archive after
registration. The workflow needs the signed input ZIP before publication.

To resume, the owner must identify the supported CLI entry point and intended
behavior, or resolve the CLI requirement through the accepted task process.
For the server, choose the standalone service with metadata and fail-closed classification or a
separately qualified classifier-enabled integration, plus format, platform
and architecture. Use fresh package-specific approval for the exact producer
commit, release version, filename and FDUpdate tuple. If approved, the
smallest standalone server preparation is a local locked build of the
existing Cargo binary with licenses and notices, without model weights or
data. The Docker recipe applies if that format is selected.

For each selected package, record deterministic assembly, exact bytes and
digest, artifact license audit and bundled notices, runtime behavior and
compatibility, then independently verify the signed manifest and local
staging or dry run. Verify the reachable input ZIP and admin-approved
destination, access policy, credential scope and protected dispatch pins.
Obtain exact artifact and production authority before the reviewed manual
dispatch. Read back upload registration, public metadata and the exact
download for each issued package.
