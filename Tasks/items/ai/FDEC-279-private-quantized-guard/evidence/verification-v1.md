# FDEC-279: private quantized tokenizer-guard qualification

Candidate base `d807849` on 2026-12-05; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The standard runtime retains its original built-in guard identity mapping. A
Linux build operator can deliberately supply an owner-only private file with a
bounded list of exact digest/purpose pairs and an owner-only target directory.
The generated identities are compiled into that separate artifact, not accepted
from a runtime API, manifest or issuer. A missing, malformed, ambiguous or
insecure requested input fails closed; no private input means the ordinary
built-in guard mapping. Original built-in model roles take precedence over any
private entry. The existing immutable model snapshot and native tokenizer/span
checks remain mandatory, and an exact list entry does not grant model-use rights.

Private build input and target are checked against the effective UID; parent
chains must be non-symlink directories owned by that UID or root and not writable
by group or others. The input must be an owner-only single-link regular file;
output must remain inside the private target and is opened no-follow and
nonblocking. A deliberately absent Cargo watch path forces the private build
script to recheck these properties even when the file's mtime is preserved.
This is a path-based check under a trusted build operator and host: an attacker
with the same UID or root during the build remains outside its guarantee. The
private list, target, binary and individual observations remain root-private.

## Verification

- AC-01: parser tests passed for valid, empty, malformed, duplicate, zero,
  oversized and invalid-encoding inputs. On Linux, 16 negative build-input cases
  rejected missing, relative, malformed, unsafe-permission, wrong-owner,
  hard-link, symlink, writable-parent, unsafe-target and FIFO cases without
  exposing identity values. An actual sequence of Cargo builds confirmed
  rechecking after chmod, same-mtime replacement, target permission change and
  restoration; disabling the opt-in removed all six private identities from the
  default binary. A direct build-script test with all native feature flags and
  no private input confirmed that those flags alone did not set the private cfg;
  it intentionally stopped before the full native build and is not an
  all-features integration test. Windows rejected a requested private build and
  the normal inference test filter passed after the environment variable was
  removed. The normal Windows core clippy check passed with warnings denied.
- AC-02: the exact-identity mapping unit test preserved original-role priority
  and rejected unknown or wrong-purpose matches. An allowlisted Q8 model opened
  without an immutable seal failed both guard purposes. A separate native test
  loaded all six exact private Q8/Q4 models one at a time through sealed
  snapshots: ordinary invented text passed for the designated purpose; three
  special markers and the wrong purpose failed for every model. Temporary
  directories are explicitly mode 0700 and cleaned on normal exit or unwind.
- AC-03: 15 isolated Python-runtime cases completed with synthetic manifests,
  the test-only issuer and authenticated original prompt. All six standard
  artifact cases rejected the derivatives; all six private cases returned
  schema-valid responses for invented input and rejected the special marker.
  Two deliberately swapped roles and one unknown technical model were rejected.
  These are guard and format observations, not accuracy or security-quality
  evaluations. FDEC-267's protected tokenizer/architecture comparisons and all
  nine source and derivative identities were rechecked after testing. The compact
  aggregate SHA-256 was
  `947e235f58c5ce3ec5e0be9a853886dcb53bf786d58750b2a1ff9290c09ad35d`.

The runtime cases used one selected model per isolated Linux x86-64 CPU unit,
2 CPU quota, 5 GiB memory maximum, zero swap, bounded task count, private network
namespace and denied sockets; every case recorded zero memory-max, OOM or
OOM-kill events. Build/test units used at most two CPUs, an 8 GiB limit and no
swap. Neither real nor historical messages, CUDA, pruning, public model copies,
production activation nor FDFiles integration were involved. The prior
security-head experiment found Q4 changes including phishing abstain-to-clear;
these new guard tests do not resolve that finding. The synthetic authority,
selected model role, actual model quality and permission for real mail all
remain separate decisions.

A separate technical agent reviewed rights boundaries and code, finding and
rechecking ownership/cache/FIFO and private temporary-directory issues, as
recorded in `independent-review-v1.md`. Its review shares the workspace and is
not legal advice or an independent organization. The first implementation and
its observations were retained privately; the corrected candidate was rebuilt
and retested. A Linux clippy run also found a pre-existing owned path comparison;
the equivalent direct comparison corrected it and the affected runtime and
native guard tests were repeated. During retesting, copied test-directory and
CMake-cache paths caused two setup failures; unique test names and a fresh
private test target corrected the environment. No failed functional case was
retried unchanged or hidden.

The source archive SHA-256 was
`b5af15b076b710a066db1eaad5035e2d15cd081d7e15771d1548819eaa3fe2fd`; the final
product overlay was
`9f10f2c0e1a4b47244137b62ed58cf5607863a6907e2b9d204d75b987f3f6d26`.
A later test-only privacy fix was transferred separately and rerun. All 74
tracked candidate source files were checked against the private VPS copy; the
private and default release packages were checked against their local protected
identities, private model hashes were absent from the default binary, and a
private scan found none in the staged public diff. Linux
private `cargo clippy --release ... --all-targets -- -D warnings`, Windows
focused inference tests and clippy, and `rustfmt --check` passed. Task-owned
Windows transfer files were removed after verification; prior denied cleanup
targets and other actors' files were not touched.

## LF-normalized product identities

- `crates/core/build.rs`: `a015b7c5dd402bcb2867295b4f46a556e1bb812d847a6b7342ae361d288e47ca`
- `crates/core/src/inference/private_guard_build.rs`: `540525f2056f84e930f17c508acfbc5982fef528ae931ef052b1906e7f10134e`
- `crates/core/src/inference/native.rs`: `429d19d6858ef7ef8ca17682f652edc210c728f8d16edb008865a5a8b4927dfa`
- `crates/core/src/inference/tests.rs`: `43565f67b5ee417d939a2d8f55b1df9ac20a1c73c9c0f85de9d310d636b2dd3f`
- `crates/core/src/inference/README.md`: `2d46c8dc1974ae812f1370912323b26a2debb5c9cf8a59c86a23128083160707`

## LF-normalized task script identities

- `aggregate.py`: `88fd22c8cd0eb41883721d2c127911dcd8f0fdf7df29816846e74aa96156e27a`
- `build_default.sh`: `702e11ba298341872da911ca4a3bb3018d20086a7926a042505f783e775c7205`
- `build_private.sh`: `6ae6969b53e3ab363a41ff1b51ba1d3913930fbbb63f7915b8dd86defd578b15`
- `clippy_private.sh`: `2d82484b8bba160526e65343fda207f638ca1a4f13bcbe83810b37a516fe4ef1`
- `guard_case.py`: `ff43586b201a64ab5b891f888caafe3643b4741788c37faabfa955833af57348`
- `prepare_fixtures.py`: `6ef2be2256da7d7b3b946fe4b21ed153aa36f29b5ab211cf82a7238a0d19f9cc`
- `provision_private_guard.py`: `1c15638e5b90210d64bb84423d43ff2a4b28ebe486cabc8706abe945c72be1ce`
- `run_cases.py`: `b57e43588894d4c4ec68a2aae32c5d74c4b6229544a9b22ff240d6febe03be2d`
- `scan_diff.py`: `4546573d6c89f38d3a183b073e65b9b8cfd8458a9ad3267ebee070cf4f7cd554`
- `setup_runtime.py`: `fa96fd6de9fad6ee2835636cea18f90cc4bd63e9f01269ce4f84dec1804c3a14`
- `source-identities.json`: `a7d539e258195cb6dbe9274246c52c27086cc76a1ee59c74c308302b5a9681b2`
- `test_all_features.py`: `558e6adb07ab137742df6fc65ffe7cf905def4121ebe2f3604aeda2e4ba63e93`
- `test_build_inputs.py`: `71c77cd065228f0180f9407a87b1e83cf77d27c2a69437b359410ab4370e09cc`
- `test_cache.sh`: `9e7fc0309c323e98874f94540342690a5cd5cc52de2ee35cd7a20eeddd9db122`
- `test_cargo_cache.py`: `04d0ebbb3674223a36574ad7074d5b8b6ca208c139278df47d94c89507cadd09`
- `test_guard_matrix.sh`: `a6fd658232980a0249a0eb3cfad50c8ca761e1d28a4de56af93f00cdc9b92762`
- `test_private.sh`: `77e3dfc636c13b0bd974148f208ef3aa7eaf8f7d76f27b905d199bb72c3332e4`
- `verify_builds.py`: `bf4920be487594ef4965be9d95bfacd0e92379b8e03c158643b61d48cc16e4cb`
- `verify_inputs.py`: `59ab051f7de56554d81b7169fd26b4cb774ae61a0f921bd95629966124b87ba8`
