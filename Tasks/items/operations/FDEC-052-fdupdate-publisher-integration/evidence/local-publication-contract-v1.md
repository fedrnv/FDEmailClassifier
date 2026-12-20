# FDEC-052 local publication integration verification and blocker

The published exclusive claim is 64dd9505a5a189c0a2dd22acc08db19b1f6e251f.
Local verification used the gpt-6.2-sol session with an enabled Windows
administrator token, Git 2.45.1.windows.1, Windows PowerShell
5.1.26100.33648 and CPython 3.13.17 standard library. The claim binds
the immutable task, owner amendment, FDTasks 5.13 policy
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a,
repository rules d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8,
and the separate native 5.6 boundary.

The exact FDUpdate upstream source is 08eb43300c7052902f57b722586ba7e564009e9f,
with canonical helper blob a3fe66d84a11b0f0091c4ec2e7842956c0837088,
SHA-256 b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08.
The public API guide blob is d531a99879667f3235bed66c85a808862563629b,
the publisher contract implementation blob is 070feba2041acf5c5624bfe6415986c0e2e4a289
and the registry implementation blob is 9753a9354c6815b86e59244cfa5b8b2fadaecd05.
The expanded unpublished workflow template uses the canonical helper and a v2
manifest binding dispatch values, approved origin, project/key IDs and artifact
target tuple. There is one upload attempt per manual run attempt.

## Local outcomes

- AC-01, AC-02 and owner amendment: python -B scripts/fdupdate/test_publication.py --upstream C:/GitHub/FDUpdate C:/GitHub/FDEmailClassifier/local passed. The managed harness called Test-StageRelease.ps1 with the exact upstream blob and staged synthetic SDK/library, CLI, server and separately admitted model artifacts. The initial local run passed and the final candidate passed after adding further negative checks. No transport reached any external service.
- AC-01: Captured the pinned helper's multipart upload and verified plan-first ordering, exact registered target, repository-scoped secret, separated GitHub/OIDC credentials, version, artifact and recipe digests, repository URL and receipt fields. A lost response after mock registration reused the same request ID and receipt on the original run with a fresh token. All four artifact kinds passed.
- AC-02: Wrong credentials/claims, rejected target scope, changed retry and mismatched receipt failed explicitly. The mock registration journal preserved its original state. Staging rejected changed or missing evidence, misscoped destination, unsafe artifact name, unsupported platform, altered or multiline comment, wrong revision or recipe, oversized/mismatched bytes, and missing model admission/rights. A repeat stage preserved the existing handoff.
- Owner amendment: Cleared code fixtures passed and their approved comments expressed free-of-charge code distribution and commercial use subject to license terms. The uncleared model was denied. Model clearance is bound separately in the manifest and protected variables.
- Source/record gate: git diff --cached --check and powershell -NoProfile -File scripts/validate_tasks/repository.ps1 run before publication. The hosted command graph remains an inactive template and its reachable wrappers perform staging, integrity and publication only. The local harness runs outside the graph.

The test harness disposed of its generated fixture under the ignored local
directory. Read-only inspection found no remaining f52 fixture root or
Python bytecode in the changed source tree.

## Blocking condition and restart

The current normal validator rejects workflows at .github/workflows while
the hosted graph is unqualified under FDEC-050. Neither the hosted workflow
nor any real FDUpdate repository registration, secret, release, weight
distribution or upload was authorized or exercised here. The exact deployed
public repository policy, configured signer, registered scopes and public
channel metadata are still unverified. The FDUpdate server supports
bound_targets, which can pin the expected GitHub identity and explicit
product/component/platform/architecture tuples. Repository-wide access derives
the source identity from the token and permits arbitrary valid targets within
that repository. The pinned example does not send an attestation.

Resume after authoritative main can admit the reviewed hosted graph and an
authorized administrator confirms the actual public repository configuration,
exact scope and supported provenance mode. Before any real dispatch, verify
the actual signed artifact/manifest and compatibility through the release
signing boundary owned by FDEC-051, resolve the exact license and approval
evidence, confirm the public channel metadata, and obtain explicit dispatch
authority. Separate model rights and admission remain mandatory for models.
Refresh the published claim and governing inputs before any continuation.
This checkpoints the locally verified implementation without closing the task
or requesting a version.

## Exact source SHA-256

- docs/release/fdupdate/README.md 5fc38c28a3da43b36f2791c4a68faf4633e6f4ab57db22b64cf0c9ccccdb396e
- docs/release/fdupdate/Stage-Release.ps1 f2b1336733952f79c5f064402a5ea4685daed13495f3544042c55905bcb5a99a
- docs/release/fdupdate/Test-StageRelease.ps1 17f5f2ee62da902676b8c4994bc9d98550f867d6000c3294ad96ee77d0105e03
- docs/release/fdupdate/fdupdate-release.yml 0988867634840055b8e7568c0a3f993d458d5a7da36698f6dbc48947b87095a2
- docs/release/fdupdate/manifest.example.json 4b15cad45b75a612272865e2c4d5609ab2f9fc21d39c7a2d0c3b609e46f6f78a
- scripts/fdupdate/test_publication.py 5a689436f031f0a9880ed824f9331b8a3230d6cc6e5beee0cde55c3dcaba9fb8
