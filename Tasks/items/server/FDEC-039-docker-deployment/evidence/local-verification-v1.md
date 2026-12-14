# FDEC-039 local verification

- Closure source commit: c09d346062e623c4470a25d95af241079d804fa2
- Real build and full Compose source commit: f6d0dadef7cdd851f7959fdab2a1d40d46dcd75b
- Closure source tree: 2fcb80ddaf1a27b55c2e1801f7a4b655d64f5742
- Real build and full Compose source tree: c3eead0b8d808c97d04995d4b151cd1be643bc29
- Read-back exclusive claim: 912f88d2cd6eb6eb3411d4b5a08adbbcfffc5943
- Policy SHA-256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
- Repository-rules SHA-256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8

## AC-01 and AC-02

| Check | Exact invocation within the prepared environment | Result |
| --- | --- | --- |
| Local Linux/amd64 image | `docker build --progress plain --platform linux/amd64 --network host --tag fdemailclassifier-local:fdec039 - < /mnt/c/GitHub/fdec039-build-context-20261214.tar`, then `FDEC_BUILD_NETWORK=host FDEC_IMAGE=fdemailclassifier-local:fdec039 BUILDKIT_PROGRESS=plain bash deploy/build.sh "$tree"` on the transferred candidate Git tree | PASS. The pinned Rust image built the locked release in about 1 minute 37 seconds. The final image reused unchanged Cargo layers and rebuilt the runtime and legal notice layers after LF correction. Local image ID `sha256:12b931c3b15f934520328c9c03f87a79ad6667774b5c90dc3ef9281898d3342a`. |
| Disposable Compose acceptance and negative fixture | `FDEC_PORT=41840 FDEC_IMAGE=fdemailclassifier-local:fdec039 bash deploy/smoke.sh`, followed by `docker ps -a` and `docker volume ls` | PASS. Missing external volume produced an explicit error and created no volume. Port zero exited with status 2 and a redacted diagnostic. The real HTTP probe passed, version reported API v1 and the actual listener was only `127.0.0.1:41840`. Classification returned HTTP 503 with `classification_unavailable`. UID/GID was 10001/10001 and both root filesystem and model mount were read-only. Overwriting the marker failed with `Read-only file system`. The external volume survived teardown, the marker survived recreation and final teardown removed the disposable project and its volume. |
| GPU profile rendering | The smoke command above ran `docker compose --env-file /dev/null -p "$project" -f compose.yaml -f compose.gpu.yaml --profile gpu config --format json` with dummy preloaded-image name, render source `/dev/dri/renderD135` and synthetic GID 109. | PASS. The opt-in profile resolved the expected separate image, explicit `rw` render-device mapping, supplemental group, no pull, host loopback configuration and read-only model volume. No accelerator was started. |
| Offline image round trip | `docker image save --output "$root/offline-image.tar" "$image"`, `sha256sum "$root/offline-image.tar"`, `docker image rm "$image"`, `docker image load -i "$root/offline-image.tar"`, `docker image inspect --format '{{.Id}}' "$image"`, then a disposable `docker run --rm --pull never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint /bin/sh "$image"` | PASS. The tag was absent following removal and reload restored the identical image ID. Archive SHA-256 `bbc6ca2b8c03dc995b4ba4290537e78454f5f19e47e6e05581a4f13990253996`. The isolated runtime reported the server version, contained project and dependency notices, and had no source tree, Cargo directory or model directory. |
| Repository and shell checks | `bash -n` on the three deployment scripts, `git diff --cached --check`, `powershell -NoProfile -File scripts/validate_tasks/repository.ps1 -Root C:/GitHub/FDEmailClassifier-fdec039-20261214` | PASS. Native validation reported 208 records and checked immutable history, graph, version requests and hosted publication boundary. |

The only mounted data was a text marker containing `synthetic marker`. The
classification request contained placeholder strings. An operator-owned SDK host,
approved model and bearer secret remain required for classification. Hardware
execution and any operator image or model qualification were outside this local
fixture. The pinned release build emitted three existing dead-code warnings
from the core crate's feature-off configuration.

## Local environment and cleanup

Windows Administrator session with Ubuntu 24.04 WSL2 x86-64 kernel
6.18.58.1-microsoft-standard-WSL2. The WSL startup warning concerned nested
virtualization. Linux container namespaces and overlayfs worked. The private
Docker 29.10.2 socket, engine data root and execution root were under the
task-owned directory. The daemon ran with `--iptables=false --ip6tables=false
--bridge=none`. For the build only, network mode host let Cargo reach crates.io
without creating a development bridge. Disposable runtime HTTP was loopback
only. Linux validation used the same staged deployment files transferred using
`git archive`. The transfer archive SHA-256 was
`976e9472a29ccb20919812cb176a62d86076c7b03e21652bcda80e7e2263a309` before
the final Compose-only init setting and its directly affected smoke check.
The final smoke used those updated files and the unchanged image.
An early verification attempt hit Windows shell CRLF in the staged scripts and
a Windows worktree pointer that Linux Git could not read. The shell paths now
pin LF, and the final test ran from the isolated Linux Git tree.

The official static downloads matched their published SHA-256 values.

- Docker Engine 29.10.2 `6813af07af22b513006ef8c5a06ce9de8e19342274fdd300999ebd11ef5501d9`
- Docker Compose 5.8.1 `cf2713394ca63900da5d00e0be12045634cea93a504e1ab2f2ae24eed7f2d359`
- Docker Buildx 0.39.1 `903090816da68f8bc1a2ff5346dd163a5adacfce4548d003c75df42cd47a9bf4`

The disposable engine listed no containers or volumes before shutdown. Its
verified owned PID received TERM and completed shutdown. Docker left an
`nsfs` mount at its private execution-root `netns/default` path. The exact
owned mount was verified and unmounted after shutdown, then the private data
root, tool downloads, local image and offline archive were removed. The Windows
transfer archives and temporary scripts were removed by exact path. No image
was pushed, no hosted workflow or deployment ran and no hardware or real
classification inputs were used. The coordinator reviewed the scoped packaging
design and flagged the notice-directory omission before final verification.
Independent Epic acceptance remains with the separately accepted D006 gate and
review tasks.

## Focused smoke assertion verification

The final follow-up changes only the Compose JSON assertion in the smoke script
and its documented host prerequisite. The image inputs, Compose configuration,
health probe and running-container checks are byte-identical to the full local
run above. For the final assertion, ran the exact GPU section from
`deploy/smoke.sh` using the portable Compose v5.8.1 executable with the same
base and GPU Compose files, `--profile gpu`, the same synthetic image, device,
group, and `config --format json`. The shipped `jq -e` filter accepted the real
render. The same filter rejected a copy whose device permissions were changed
to `r`. Ran `bash -n deploy/smoke.sh`. Verified and used the official jq 1.8.1
Linux x86-64 binary SHA-256
`020468de7539ce70ef1bceaf7cde2e8c4f2ca6c3afb84642aabc5c97d9fc2a0d`.
The follow-up needed no Docker daemon. Its private directory, tools, rendered
config and Windows helper were removed after the check.
