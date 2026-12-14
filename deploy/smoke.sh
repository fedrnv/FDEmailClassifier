#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "$0")"
: "${FDEC_PORT:?Set a free unprivileged loopback port for the disposable test}"
if [[ ! $FDEC_PORT =~ ^[0-9]{4,5}$ ]] || (( 10#$FDEC_PORT < 1024 || 10#$FDEC_PORT > 65535 )); then
    echo 'Choose an unprivileged numeric port from 1024 through 65535.' >&2
    exit 2
fi
if [[ -n $(ss -H -ltn "sport = :$FDEC_PORT") ]]; then
    echo 'The selected port is already in use.' >&2
    exit 2
fi
export FDEC_IMAGE=${FDEC_IMAGE:-fdemailclassifier-local:standalone-v1}
test_dir=$(mktemp -d)
project="fdec-smoke-$(basename -- "$test_dir" | tr -cd '[:alnum:]' | tr '[:upper:]' '[:lower:]')"
export FDEC_MODEL_VOLUME="$project-models"
export FDEC_PORT
volume_owned=false
compose=(docker compose --env-file /dev/null -p "$project" -f compose.yaml)
gpu=("${compose[@]}" -f compose.gpu.yaml --profile gpu)

cleanup() {
    local status=$?
    "${compose[@]}" down --remove-orphans >&2 || status=1
    if $volume_owned; then
        docker volume rm "$FDEC_MODEL_VOLUME" >&2 || status=1
    fi
    if [[ -n $(docker ps -aq --filter "label=com.docker.compose.project=$project") ]]; then
        status=1
    fi
    rm -f -- "$test_dir/output" "$test_dir/gpu.json" "$test_dir/response"
    rmdir -- "$test_dir"
    if (( status == 0 )); then
        echo 'PASS: HTTP liveness, local-only listener, fail-closed classification, persistent read-only models, opt-in GPU configuration and teardown.'
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

docker image inspect "$FDEC_IMAGE" >/dev/null
FDEC_GPU_IMAGE=fdemailclassifier-fixture:vulkan \
FDEC_GPU_RENDER_NODE=/dev/dri/renderD135 FDEC_GPU_RENDER_GID=109 \
    "${gpu[@]}" config --format json > "$test_dir/gpu.json"
python3 - "$test_dir/gpu.json" <<'PY'
import json
import sys

with open(sys.argv[1]) as file:
    service = json.load(file)["services"]["classifier"]
assert service["image"] == "fdemailclassifier-fixture:vulkan"
assert service["profiles"] == ["gpu"]
assert service["devices"] == [
    {"source": "/dev/dri/renderD135", "target": "/dev/dri/renderD128", "permissions": "rw"}
]
assert service["group_add"] == ["109"]
assert service["pull_policy"] == "never"
assert service["network_mode"] == "host" and not service.get("ports")
assert service["init"] is True
assert service["volumes"][0]["read_only"] is True
PY

if docker volume inspect "$FDEC_MODEL_VOLUME" >/dev/null 2>&1; then
    echo 'The disposable volume name already exists.' >&2
    exit 1
fi
if "${compose[@]}" up --detach --wait --wait-timeout 20 > "$test_dir/output" 2>&1; then
    echo 'Compose unexpectedly accepted a missing external volume.' >&2
    exit 1
fi
cat "$test_dir/output"
grep -F "$FDEC_MODEL_VOLUME" "$test_dir/output" >/dev/null
grep -E 'external|not found' "$test_dir/output" >/dev/null
if docker volume inspect "$FDEC_MODEL_VOLUME" >/dev/null 2>&1; then
    echo 'Compose created the missing external volume.' >&2
    exit 1
fi

docker volume create "$FDEC_MODEL_VOLUME" >/dev/null
volume_owned=true
docker run --rm --pull never --network none --read-only --cap-drop ALL \
    --security-opt no-new-privileges --user 0:0 \
    --mount "type=volume,source=$FDEC_MODEL_VOLUME,target=/models,volume-nocopy" \
    --entrypoint /bin/sh "$FDEC_IMAGE" -ec 'umask 022; printf "synthetic marker\n" > /models/sentinel'

if FDEC_PORT=0 "${compose[@]}" up --detach --wait --wait-timeout 20 > "$test_dir/output" 2>&1; then
    echo 'Compose unexpectedly accepted a zero port.' >&2
    exit 1
fi
cat "$test_dir/output"
FDEC_PORT=0 "${compose[@]}" logs classifier | grep -F 'numeric loopback address and nonzero port' >/dev/null
"${compose[@]}" down

"${compose[@]}" up --detach --wait --wait-timeout 30
container=$("${compose[@]}" ps -q classifier)
test "$(docker inspect --format '{{.State.Health.Status}}' "$container")" = healthy
test "$(docker inspect --format '{{.HostConfig.Init}} {{.HostConfig.ReadonlyRootfs}} {{range .Mounts}}{{if eq .Destination "/models"}}{{.RW}}{{end}}{{end}}' "$container")" = 'true true false'
test "$(ss -H -ltn "sport = :$FDEC_PORT" | awk '{print $4}')" = "127.0.0.1:$FDEC_PORT"
"${compose[@]}" exec -T classifier sh -ec '
    test "$(id -u):$(id -g)" = "10001:10001"
    test "$(cat /models/sentinel)" = "synthetic marker"
    if (printf "mutation\n" > /models/sentinel); then exit 1; fi
'

url="http://127.0.0.1:$FDEC_PORT"
request=(curl --noproxy '*' --silent --show-error --max-time 4)
test "$("${request[@]}" --fail "$url/health")" = '{"status":"ok"}'
"${request[@]}" --fail "$url/version" | grep -F '"api_version":"1"' >/dev/null
test "$("${request[@]}" --output "$test_dir/response" --write-out '%{http_code}' \
    --header 'Content-Type: application/json' --data '{"subject":"Synthetic","body":"Synthetic","format":"plain"}' \
    "$url/v1/classify")" = 503
test "$(cat "$test_dir/response")" = '{"error":"classification_unavailable"}'

"${compose[@]}" down
docker volume inspect "$FDEC_MODEL_VOLUME" >/dev/null
"${compose[@]}" up --detach --wait --wait-timeout 30
"${compose[@]}" exec -T classifier sh -ec 'test "$(cat /models/sentinel)" = "synthetic marker"'
