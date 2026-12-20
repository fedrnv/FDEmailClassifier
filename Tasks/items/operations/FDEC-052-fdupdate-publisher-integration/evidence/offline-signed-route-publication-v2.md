# FDEC-052 offline signed route publication and live blocker

The published owned resumption is `828b36a8e87b09c8227a006cf8d5f57b6d783a6f`.
The verified and published source is `0a9a5bf7c7e4ba186cb999ecccad826bf469c568`, exact tested tree
`130cd8f902eea299751b787b700b23da6485d3aa`. The verification used the FDTasks 5.13 policy
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and repository rules
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`. The common manual-development
route applied. Native 5.13 admission remains separately unqualified.

## Focused local results

- PASS `cargo build --manifest-path scripts/release/Cargo.toml --locked --offline`
  using Rust and Cargo 1.98.0 on Windows, with locked cached dependency inputs and
  the published FDEC-051 sources. The compiled synthetic verifier SHA-256 was
  `55fb37597cbaed9be97e43ea1428576c6ad497c3810cd6b5d8548e33027a3243`.
- PASS `python -B scripts/fdupdate/test_publication.py --upstream C:/GitHub/FDUpdate <managed-root>/run <managed-root>/target/debug/fdec-release-manifest.exe`
  using CPython 3.13.17, Windows PowerShell 5.1 and Git 2.45.1.windows.1.
  The pinned helper from FDUpdate `08eb43300c7052902f57b722586ba7e564009e9f`
  ran against mocked GitHub, OIDC and FDUpdate transport. The actual compiled tool
  signed and verified synthetic SDK, CLI, server and separately admitted model
  artifacts at the exact staging boundary. Scope and approval were checked, a
  lost response reused the original request and receipt, and changed retry and
  bad receipts failed while preserving the mock registration.
- PASS negative cases for missing or altered trust inputs and signed identities.
  These included invalid signature, wrong public key and compatibility, a
  signature for a different file, incorrect version, producer SHA, artifact kind,
  license and model admission. The harness rejected each invalid candidate before
  issuing a new publisher handoff.
- PASS `git diff --cached --check` and
  `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` for the
  source candidate. The workflow entrypoints reviewed were explicit dispatch,
  Bash revision checks, pinned checkout, PowerShell exact-byte staging and
  verification, and the pinned Python publisher for OIDC, plan, upload and receipt.
  The mock transport and acceptance code runs locally. The active workflow tree
  contains only `build.yml` and `cleanup.yml`.

The owner removed the two previously blocked scratch directories, and their
absence was confirmed again. The new Cargo cache, build and target directories,
temporary parent, and pinned-publisher/fixture scratch were inside one managed
Python temporary directory under `local` from creation. Its context exited cleanly
and its absence was checked before the source commit. The older candidate
repository was retained per the owner's request to leave other files during
manual cleanup. All five file and Git-blob identities match the original blocker
evidence. The intervening accepted FDEC-053 changes did not alter these paths
or the verifier inputs.

## External blocker and exact restart condition

The owner reported that the exact public FDUpdate repository is not configured.
Obtain authorized administrator confirmation of the actual public repository,
precise GitHub identity, explicit bound target scopes, supported provenance
mode, public channel presentation, and signing authority. In the reviewed
upstream source, the ordinary Create repository action creates repository-wide
publication access. Confirm the supported provisioning route for the exact
`bound_targets` configuration before using it. The pinned publisher example
does not send an attestation, so confirm server compatibility with its supported
provenance mode.

Admit the exact reviewed hosted graph and verify the Linux PowerShell runner
and prepared inputs under separate operational authorization. Verify the actual
signed manifest and artifact, release approval and license evidence, and
separate model admission and redistribution rights where applicable. Obtain
explicit authorization for any real dispatch. This offline source change
involved synthetic inputs and mocked transport. FDEC-052 remains Blocked
pending these conditions.

## Published candidate identities

- `docs/release/fdupdate/README.md` | Git blob `8e43f88e2284b350d87a8af9d696a91ba8167eb1` | SHA-256 `58f06735d2ef4ac507f883069005abd1e41eea8332939c2b573ee9c39ca38656`
- `docs/release/fdupdate/Stage-Release.ps1` | Git blob `d0f97353ad8f7e6cae4564b61dfc14431ac87f4e` | SHA-256 `ad212061fae2cbccaf9441b174764955e94bd49a39d1b919828cb332c21ef35b`
- `docs/release/fdupdate/Test-StageRelease.ps1` | Git blob `de5a1e2932e3c38c1b060602159beee34495a436` | SHA-256 `cfa825f2e13bdf3fd1e00ce12958c8a8b9636bcf8ad289006838f79823045e81`
- `docs/release/fdupdate/fdupdate-release.yml` | Git blob `1dab52d2fa7cd9324462087e2bd77e3fce4d6f5f` | SHA-256 `5b18a26fd7167ed4a010e90949a0214c976b3e26a957a9f147f28ae335fa64dc`
- `scripts/fdupdate/test_publication.py` | Git blob `a2f6edb43fd332a92624facc97a68ee3b8ab12e4` | SHA-256 `58751cf80021691c6c863fd2a98c14930f603ffd3c890555f5651709f57e3743`
