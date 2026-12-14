#!/bin/bash
set -eu

port=${FDEC_PORT-8080}
case "$port" in
    ''|*[!0-9]*) exit 1 ;;
esac

exec timeout 3 bash -ec '
    exec 3<>"/dev/tcp/127.0.0.1/$1"
    printf "GET /health HTTP/1.1\r\nHost: 127.0.0.1:%s\r\nConnection: close\r\n\r\n" "$1" >&3
    IFS= read -r status <&3
    [[ $status == $'"'"'HTTP/1.1 200 OK\r'"'"' ]]
' healthcheck "$port"
