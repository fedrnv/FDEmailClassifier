# FDEC-041 local D006 integration verification

- Tested source `4dee04f7b21a8b66e21568268ff47684a38c9160`, tree
  `a9cace39c07ab94bd03523540d438498c6af754f`, read-back exclusive claim
  `f5fc28d677237a5f4ecff03e4ff278b7357dc417`.
- Executor Codex, owner-selected `gpt-6.2-sol`, enabled Windows Administrator.
- FDTasks 5.13 developer policy SHA-256
  `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
  Native FDTasks 5.6 review policy SHA-256
  `ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403`.
- Repository rules SHA-256
  `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

## AC-01 and AC-02

| Check | Exact procedure on the frozen candidate | Result |
| --- | --- | --- |
| Windows service and public client | `powershell -NoProfile -File scripts/d006-service-gate.ps1 -Candidate $candidate -Scratch $scratch` with the full source SHA and an owned empty temporary directory on Windows x86-64, Rust and Cargo 1.98.0, system curl 8.21.0. | PASS. `cargo test --locked --offline -p fdemailclassifier-server -- --test-threads=1` passed five actual loopback tests. `cargo test --locked --offline --manifest-path examples/http/Cargo.toml -- --test-threads=1` passed the separate executable integration test. The guide and example links, v1 OpenAPI request and response references, synthetic request fixture and all 103 example registry checksum tuples matched the public contracts and root lock. |
| Linux/amd64 image and artifact integrity | `FDEC_BUILD_NETWORK=host BUILDKIT_PROGRESS=plain bash scripts/d006-deploy-gate.sh "$candidate" "$scratch" 41841` in Ubuntu 24.04 WSL2 x86-64 kernel 6.18.58.1. The wrapper ran `deploy/build.sh "$candidate"` and saved, removed and reloaded the image. | PASS. The pinned CPU release built from the locked archive in 2 minutes 19 seconds, with three existing feature-off dead-code warnings. Offline reload restored image `sha256:0d325ad49fd4d58465ea5929efb1ceaf4985fd76479ee6d260ba32e2910eb3cc` from archive SHA-256 `d9495168dd28acf1f3b66f57b8ced6653832c66c4e3749a3c886dae8fb11290a`. A `--network none --pull never` container exposed the binary and verified 115 packaged project and dependency notice files byte for byte. It contained no source, Cargo or model directory. |
| Real Compose, offline-capable and negative boundaries | The same Linux invocation ran `deploy/smoke.sh` against the reloaded image and the private engine. | PASS. Compose refused missing external model volume without creating one and rejected zero port with the expected diagnostic. Liveness and API version passed on `127.0.0.1:41841` as the only listener on that port. The standalone service returned HTTP 503 `classification_unavailable`. UID/GID was 10001/10001. The root filesystem and model mount were read-only. A synthetic marker rejected mutation and survived service recreation. No-pull service teardown removed the temporary container and volume. The GPU profile was rendered with the synthetic device and group, and no accelerator ran. |
| Native ledger boundary | `powershell -NoProfile -File scripts/validate_tasks/repository.ps1 -Root (Get-Location).Path` in the canonical Windows checkout. `git diff --cached --check` and shell parsing checks covered the gate sources. | PASS on the exact candidate. Native validation reported 208 records and checked immutable history, graph, version requests and hosted publication boundary. |

The five service tests covered the OpenAPI and classification schemas served
over loopback, strict body and media validation, byte and batch bounds,
numeric Host and browser Origin checks, bearer denial and shared rate recovery.
The synthetic worker demonstrated ordered batch results, overload bounds,
queued and active cancellation on disconnect, timeout without partial results,
and recovery. The independent public client exercised valid advisory output,
redacted bearer rejection, redirect refusal, malformed and oversized replies
and the actual metadata-only service with HTTP 503.

The prior FDEC-038 audited server and core source, root lock, pinned toolchain,
license policy and tracked dependency notice inputs are byte-identical.
Its license result and prior RUSTSEC-2026-0620 Dalek 4.1.3 advisory assessment
carry forward by reference for the pinned stable local target. This gate
performed current lock and image notice checks. A current advisory assessment
and a release qualification remain separate. [FDEC-038 evidence](../../../server/FDEC-038-service-authorization/evidence/local-verification-v1.md)

## Local environment and cleanup

The official tool downloads matched the earlier FDEC-039 SHA-256 values.

- Docker Engine 29.10.2 `6813af07af22b513006ef8c5a06ce9de8e19342274fdd300999ebd11ef5501d9`
- Docker Compose 5.8.1 `cf2713394ca63900da5d00e0be12045634cea93a504e1ab2f2ae24eed7f2d359`
- Docker Buildx 0.39.1 `903090816da68f8bc1a2ff5346dd163a5adacfce4548d003c75df42cd47a9bf4`
- jq 1.8.1 `020468de7539ce70ef1bceaf7cde2e8c4f2ca6c3afb84642aabc5c97d9fc2a0d`

The Linux engine used its own Unix socket, data, execution and configuration
roots with `--iptables=false --ip6tables=false --bridge=none`. The first
candidate transfer stalled in the Windows filesystem boundary before the
engine started. The owned Git pack was stopped and that scratch lifetime
ended. The subsequent read-only GitHub fetch checked out the exact published
SHA on the Linux filesystem and confirmed the tested tree. Build-only host
networking let the local build retrieve public pinned inputs. The runtime
used the loaded local image. Links and tests used synthetic local artifacts.

The Windows Cargo scratch directory is absent and loopback port 18740 is
available. Linux cleanup confirmed zero containers and volumes, removed the
gate tag and archive, and confirmed the port was no longer listening. The verified private daemon exited with status zero and its exact owned default `nsfs` mount was unmounted after shutdown.
The owning Linux scratch lifetime removed the checkout, tool downloads and
engine directories. The isolated Windows ledger checkout is scheduled for
ordinary Git worktree removal after closure publication readback.

All classification fixtures and tokens were synthetic. GPU coverage ends at
opt-in rendering. Independent D006 acceptance remains with FDEC-042.
