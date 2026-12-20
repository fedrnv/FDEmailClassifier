# FDEC-052 pinned FDUpdate backend fixture verification

Manual resumption and [readiness](pinned-fdupdate-backend-readiness-v1.json)
were published and read back at
`9959b8c6f570e85531651b0e6b3b431bacca2684`. FDTasks 5.13 policy
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`
and FDEmailClassifier repository rules
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`
govern this checkpoint. The upstream checkout was a disposable Git export of
FDUpdate `08eb43300c7052902f57b722586ba7e564009e9f`, tree
`ce9e6ee044ead628c6e44c6f2beba8b4a5a36fc8`, with all 3,728 exported files
verified against the Git blobs. The upstream FDTasks 5.7 policy hash is
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The original Cargo lock SHA-256 is
`9ba45944dc1958e874194996e3bc3c2fc9516edde48a75e5c65253befde5eec6`;
the original Cargo configuration SHA-256 is
`2fea7151002d31a1593dba027576521f3ea2188d80833e51444f9bbe3ea1624c`.
Cargo and rustc 1.98.0 used the x86_64 Windows MSVC toolchain on Windows
Server 2025 build 26100. The task-local Cargo cache used locked crates.io
dependencies and upstream's vendored COT SDK source replacement.

## Focused results

- PASS `cargo +1.98.0 test --locked -p fdupdate-repository-registry --test publication_scopes --test repository_keys`.
  Four publication scope cases and two repository key cases passed, with none
  filtered. The registry fixture verified legacy-state compatibility, exact
  publication scope updates, rotation and stale-writer rejection, preservation
  on invalid or scoped-admin writes, one winner for concurrent updates, and
  the authority guard. The owner CLI fixture checks the durable update before
  it emits a rotated test secret. The key fixture distinguishes the broader
  Repository mode from the explicit BoundTargets registry path and verifies
  legacy-upgrade rotation and installation-scope preservation.
- PASS `cargo +1.98.0 test --locked -p fdupdate-github-publisher --test gateway explicit_private_platform_scopes_publish_two_signed_targets_and_reject_every_other_tuple -- --exact`.
  The exact case passed, with nine unrelated gateway tests filtered. The
  in-process gateway authorized the two configured synthetic Linux x86_64
  targets using the current credential generation and its fixed test GitHub
  claims. The local fixture backend committed two releases, the trust reader
  verified the signed manifests, identical retries returned the same receipts,
  and the reopened gateway contained both publication records. Wrong product,
  component, platform, architecture, mixed target and workflow ref were
  rejected. The old secret and the old publisher handle were rejected.

The [exact SDK offline checkpoint](exact-sdk-offline-publication-v1.md) separately
verified the approved 330,489-byte SDK archive through FDEmailClassifier's
stager and the pinned FDUpdate Python publisher against its mock HTTP peer.
This checkpoint exercises FDUpdate's own registry and gateway code with upstream synthetic fixtures. It uses separate targets and
temporary state, so the exact SDK archive never reached the backend fixture.
The private test repository and in-process fixture provide no deployed public
HTTP or GitHub OIDC acceptance evidence. Independent activation review remains
pending. The disposable source, Cargo workspace outputs and publication checkout
share one prevalidated project-local scratch scope, scheduled for removal
after exact remote readback of this checkpoint.

## Administrator handoff

The pinned [owner-authenticated, CSRF-checked creation handler](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/crates/fdupdate-web/src/main.rs#L6289)
uses `create_repository` with the explicit product, component and GitHub fields
for BoundTargets. Create the public record binding `fedrnv/FDEmailClassifier`,
`fedrnv/FDEmailClassifier/.github/workflows/publish.yml@refs/heads/main`,
`fdupdate-release` and `refs/heads/main`. Use the administrator-confirmed
primary product/component and approved exact platform and architecture tuples.
Apply the [owner-only scope CLI](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/platform-self-update.md#L109)
against the configured registry state and current credential generation.
Include the primary product/component in the exact allowlist and transfer the
rotated one-time publishing secret to the protected GitHub environment.

FDEC-052 remains Blocked pending administrator provisioning of the public
exact-bound repository and protected GitHub environment, independent exact
activation review, runner qualification and explicit operator approval for
the live release. The D008 dependency-cycle decision remains with the owner.
