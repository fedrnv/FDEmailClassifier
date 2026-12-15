#!/usr/bin/env bash
# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail

candidate=${1:?Pass the full tested Git commit}
scratch=$(realpath -- "${2:?Pass an empty caller-managed scratch directory}")
port=${3:?Pass a free unprivileged numeric loopback port}
cd -- "$(dirname -- "$0")/.."
root=$(pwd -P)
if [[ ! $candidate =~ ^[0-9a-f]{40}$ || $(git rev-parse HEAD) != "$candidate" ||
      -n $(git status --porcelain --untracked-files=all) ]]; then
    echo 'Check out the exact candidate in a clean worktree.' >&2
    exit 2
fi
if [[ ! -d $scratch || $scratch == "$root" || $scratch == "$root/"* ||
      -n $(find "$scratch" -mindepth 1 -maxdepth 1 -print -quit) ]]; then
    echo 'Supply an empty, caller-managed scratch directory outside the checkout.' >&2
    exit 2
fi
if [[ $(uname -sm) != 'Linux x86_64' || -n ${DOCKER_CONTEXT:-} ||
      ${DOCKER_HOST:-} != unix:///* || ! -S ${DOCKER_HOST#unix://} ||
      $DOCKER_HOST == unix:///var/run/docker.sock || $DOCKER_HOST == unix:///run/docker.sock ]]; then
    echo 'Use a private disposable Linux/amd64 Docker engine on its own Unix socket.' >&2
    exit 2
fi
if [[ ! $port =~ ^[0-9]{4,5}$ ]] || (( 10#$port < 1024 || 10#$port > 65535 )); then
    echo 'Choose an unprivileged numeric port from 1024 through 65535.' >&2
    exit 2
fi
if [[ -n $(ss -H -ltn "sport = :$port") ]]; then
    echo 'The selected port is already in use.' >&2
    exit 2
fi
containers=$(docker ps -aq)
volumes=$(docker volume ls -q)
images=$(docker image ls -aq)
if [[ -n $containers || -n $volumes || -n $images ]]; then
    echo 'The private Docker engine must start with empty container, image and volume lists.' >&2
    exit 2
fi

export FDEC_IMAGE="fdemailclassifier-local:d006-$candidate"
export FDEC_PORT=$port
archive="$scratch/image.tar"
cleanup() {
    local status=$?
    if docker image inspect "$FDEC_IMAGE" >/dev/null 2>&1; then
        docker image rm "$FDEC_IMAGE" || status=1
    fi
    rm -f -- "$archive" || status=1
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

printf 'D006 deployment candidate %s tree %s\n' "$candidate" "$(git rev-parse 'HEAD^{tree}')"
docker version --format '{{.Client.Version}} {{.Server.Version}}'
docker compose version
docker buildx version
jq --version
for hook in deploy/build.sh deploy/smoke.sh deploy/healthcheck.sh; do
    bash -n "$hook"
done
bash deploy/build.sh "$candidate"
identity=$(docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' "$FDEC_IMAGE")
[[ $identity == sha256:*' linux/amd64' ]]
printf 'CPU image %s\n' "$identity"
docker image save --output "$archive" "$FDEC_IMAGE"
(cd -- "$scratch" && sha256sum image.tar)
docker image rm "$FDEC_IMAGE"
if docker image inspect "$FDEC_IMAGE" >/dev/null 2>&1; then
    echo 'The image tag remained present before offline reload.' >&2
    exit 1
fi
docker image load -i "$archive"
test "$(docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' "$FDEC_IMAGE")" = "$identity"

notice_files=$(git ls-files -- LICENSE NOTICE docs/legal/THIRD_PARTY.md 'docs/api/dependency-audit*.md' docs/api/dependency-notices)
mapfile -t notice_paths <<< "$notice_files"
expected_notices=$(sha256sum -- "${notice_paths[@]}")
actual_notices=$(docker run --rm --pull never --network none --read-only --cap-drop ALL \
    --security-opt no-new-privileges --entrypoint /bin/sh "$FDEC_IMAGE" -ec '
        command -v fdemailclassifier-server >/dev/null
        test ! -e /src && test ! -e /models && test ! -e /usr/local/cargo
        cd /usr/share/doc/fdemailclassifier
        sha256sum -- "$@"
    ' d006 "${notice_paths[@]}")
test "$actual_notices" = "$expected_notices"
printf 'PASS: offline reload and %s exact license and notice files.\n' "${#notice_paths[@]}"

bash deploy/smoke.sh
test -z "$(docker ps -aq)"
test -z "$(docker volume ls -q)"
test -z "$(ss -H -ltn "sport = :$port")"
test "$(git rev-parse HEAD)" = "$candidate"
test -z "$(git status --porcelain --untracked-files=all)"
