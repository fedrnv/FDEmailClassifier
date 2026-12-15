# D006 local integration gate

Run both phases against clean checkouts of the same full candidate commit. The
phases print the commit and tree. Record both identities, tool versions, test
results, image ID, image archive hash and disposition of disposable resources.
A failed phase means the gate has failed.

## Service and client on Windows

Use the repository-pinned Rust toolchain, a populated Cargo registry cache and
the system curl. Keep numeric loopback port 18740 free for the public example's
independent listener fixture. Supply a caller-owned empty temporary directory
outside the checkout and dispose of it after the command exits.

```powershell
powershell -NoProfile -File scripts/d006-service-gate.ps1 -Candidate $candidate -Scratch $scratch
```

The phase runs the locked server and independent example tests offline and
serially. Server fixtures use actual loopback connections to check the served
schemas, input/media limits, Host and Origin handling, bearer challenges,
shared rate and job limits, ordered batch results, cancellation and recovery.
The client executable verifies the synthetic HTTP contract and the standalone
service's 503. It rejects malformed, oversized and redirected responses without
emitting a decision. The script also checks the integration guide and example
links, their REST v1 boundary and the example lock's registry checksums against
the root lock.

## Linux/amd64 image and Compose

Use an empty disposable Linux engine with its own local Unix socket, data and
execution directories. Set `DOCKER_HOST` to that socket and leave
`DOCKER_CONTEXT` unset. Keep the engine, client configuration, downloads and
scratch under caller-owned temporary lifetimes. Docker Engine 29.10.2,
Compose 5.8.1, Buildx 0.39.1 and jq 1.8.1 are the verified tool versions.
The [FDEC-039 verification](../../Tasks/items/server/FDEC-039-docker-deployment/evidence/local-verification-v1.md)
records the official tool checksums and private engine settings. The Dockerfile
and root lock pin the image bases and Rust dependencies. The build may need
public registry access for those inputs. An engine without a bridge can use
`FDEC_BUILD_NETWORK=host` for the build.

```sh
bash scripts/d006-deploy-gate.sh "$candidate" "$scratch" 41841
```

Set `$scratch` to a separate empty caller-owned temporary directory outside
the checkout. Choose a free loopback port in the unprivileged range. The phase
builds the exact Git tree through `deploy/build.sh`, saves and reloads the same
image, and verifies its notices in a network-disabled, no-pull container.
`deploy/smoke.sh` exercises the reloaded image with Compose's no-pull policy.
The probe checks health, API version, numeric loopback and the actual
standalone 503. A synthetic marker in an external model volume survives
recreation and rejects writes from the non-root, read-only service. Missing
volume and invalid port explicitly fail. The optional GPU profile is checked
through configuration rendering with a synthetic device path. The phase
verifies the disposable containers, volume and listener are gone. Stop the
private engine and dispose of its owned directories after the phase.

The gate uses synthetic data and checks local advisory service behavior.
Hardware execution, model admission, mail quality and distribution require
their own evidence and authorization.
