# Run the local REST service with Docker

Use Linux x86-64 Docker Engine with BuildKit and the Compose plugin. The service
binds to `127.0.0.1` in the Docker host's network namespace. Connect from that
same Linux host using the numeric address. Host networking shares the host's
network namespace with the container, so run only an image you trust. The
standalone service has no model or external network dependency. See the [REST API
v1 contract](../api/rest-api-v1.md) and [Docker host network documentation](https://docs.docker.com/engine/network/drivers/host/).

## Build and start

Run these commands from the repository root in a Bash shell. Build from the
desired reviewed Git revision. The script sends a Git archive of the required
source and documentation paths to Docker. Untracked files, Git history, local
configuration, model stores and training data are outside that context. The
Dockerfile uses architecture-specific Docker Official Image digests and builds
the server with the locked Rust dependencies. The initial build needs access to
the official base images and the locked crates. Avoid building with the full
checkout as the Docker context.

```sh
bash deploy/build.sh HEAD
export FDEC_IMAGE=fdemailclassifier-local:standalone-v1
export FDEC_PORT=8080
export FDEC_MODEL_VOLUME=fdec-models-dev-v1
docker volume create "$FDEC_MODEL_VOLUME"
docker compose -f deploy/compose.yaml up -d --wait
curl --noproxy '*' --fail "http://127.0.0.1:$FDEC_PORT/health"
curl --noproxy '*' --fail "http://127.0.0.1:$FDEC_PORT/version"
```

The empty development volume is sufficient for metadata and liveness. Choose
a free decimal port from 1024 through 65535 on the host. The server rejects
invalid addresses and port zero, and this Compose configuration fixes the
address to `127.0.0.1`. The in-container HTTP probe checks `/health` on that
same port. A healthy response reports process liveness. The standalone command
serves REST v1 metadata and returns HTTP 503 `classification_unavailable` on
classification routes, even if an operator mounts files in `/models`.

```sh
docker compose -f deploy/compose.yaml down
```

Compose requires the named volume to exist and mounts it read-only without
copying image contents into it. Stopping, removing or recreating a container
leaves this external volume available. For a disposable synthetic test, set
`FDEC_PORT` to a free unprivileged port and run `bash deploy/smoke.sh` with
`FDEC_IMAGE` set to the built standalone image. The test needs `curl`, `ss` and
Python 3 on the Linux host and cleans up its own containers and fixture volume.

## Offline operation

Compose uses the image already present in the local engine and has pulling
disabled. On an offline host, load the approved Linux x86-64 image archive from
trusted transport. Verify the archive against the approved checksum before
loading and compare the resulting `docker image inspect` ID against the expected
ID before startup. Use a distinct local tag for the approved release and set
`FDEC_IMAGE` to that tag. A preloaded registry digest reference also works when
the engine retains that reference. Keep an authorized copy of the previous image
and volume name for rollback. The repository does not publish an image archive.

```sh
sha256sum --check approved-image.tar.sha256
docker image load -i approved-image.tar
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' "$FDEC_IMAGE"
```

## Run an operator-owned SDK host

Classification needs a separately approved local image that embeds the Rust
SDK v1 and the REST service. The host must independently verify model files,
licenses, integrity and compatibility, run the SDK admission flow, and supply
`HostClassifier` with both the trusted input authorization callback and its
pre-publication recheck. Configure its bearer from operator-controlled secret
storage using `HostClassifier::with_bearer_token`, and call `serve` only after
those checks succeed. Use the existing [Rust SDK documentation](../sdk/rust/README.md)
and [REST threat model](../security/rest-service-threat-model.md) for the trust
contract. The standard image and sample configuration contain no credentials.

Use the Compose configuration with `FDEC_IMAGE` set to the trusted preloaded
SDK host image. Its entrypoint must accept `--listen 127.0.0.1:<port>`, provide
`/usr/local/bin/fdec-healthcheck` against the v1 liveness route and honor the
read-only root and model files with UID/GID `10001:10001`. This can be done by
using the standalone runtime image as the local base and replacing its executable
with the operator's compatible host. Configure host-specific admission and secret
storage in an operator-owned Compose override outside the checkout. Preserve the
same numeric loopback binding and use host-restricted authorization for clients.

To prepare model storage, create a new distinct versioned external volume and
use a separate authorized import process to copy only approved regular files
into it. Verify the imported contents and set permissions readable by the
container UID before selecting the volume in `FDEC_MODEL_VOLUME`. Use local
operator storage for the import source. Stop on any failed copy, integrity,
compatibility or license check, and leave the currently selected volume alone.
The embedding host owns runtime admission. Mounting the volume gives that host
read access to the staged files, and switching the name alone does not activate a
model.

## Optional Vulkan GPU profile

Use the GPU override only with an operator-approved, preloaded Linux x86-64 SDK
host image compiled and qualified with the supported Vulkan backend and compatible
Vulkan loader and user-space driver. The host needs a compatible kernel driver
and an accessible authorized `/dev/dri/renderD*` character device. Select a
single render node and use its numeric group (`stat -c '%g' /dev/dri/renderD128`).
The profile grants that node to the service with `rw` permissions and adds its
group. The service still runs non-root with all Linux capabilities dropped.

```sh
export FDEC_GPU_IMAGE=local-sdk-host:vulkan-approved
export FDEC_GPU_RENDER_NODE=/dev/dri/renderD128
export FDEC_GPU_RENDER_GID="$(stat -c '%g' "$FDEC_GPU_RENDER_NODE")"
docker compose -f deploy/compose.yaml -f deploy/compose.gpu.yaml --profile gpu config
docker compose -f deploy/compose.yaml -f deploy/compose.gpu.yaml --profile gpu up -d --wait
```

Use those same files and profile for `down`. The override replaces the CPU
service for that project. Device provisioning alone does not qualify the
operator image or establish GPU inference. Before using classification, verify
the approved SDK host and model behavior on the intended hardware. Consult the
[Docker Compose profiles](https://docs.docker.com/compose/how-tos/profiles/) and
[device mappings](https://docs.docker.com/reference/compose-file/services/#devices).
