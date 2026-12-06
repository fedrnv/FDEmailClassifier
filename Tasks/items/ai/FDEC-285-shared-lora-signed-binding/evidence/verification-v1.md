# FDEC-285 verified shared LoRA binding

## Result and boundary

The Linux 64-bit internal preparation binds the selected manifest's base and
both exact adapter path identities to an existing language-bound signed-use
observation. It retains one sealed base and only the requested adapters for
any of the seven nonempty profiles, using the existing shared snapshot budget.
The original selected description and metadata are checked and both original
merged models are streamed and verified without retaining their bytes. Adapter
scale is fixed at 1.0. All component and role identities are determined from
the exact previously verified manifest, not from inference output. Missing or
ambiguous manifest records, invalid identities, unavailable or changed required
files, size mismatch, unsupported registry mode and quota errors fail closed.
The trusted manifest issuer remains responsible for assigning correct semantics
to the paths; a signed manifest alone does not establish model equivalence.

The returned internal object exposes only role identities and profile, never a
file, lease, model, tokenizer guard or worker. It holds protected files and
rejects use after fork. Every checked-view method also checks the origin PID,
including views obtained before fork; a test-only snapshot accessor is absent
from ordinary builds. A failed signed-use recheck invalidates the previous
observation. The trustworthiness of keys, current status, time and rollback
protection remains external; an observation can become stale immediately. A
future native bridge must independently protect PID, file origin and lifetime at
the actual native boundary. No real mail, trained weights, inference admission,
model distribution, production activation, CUDA, pruning or FDFiles integration
is included.

## Verification

Source baseline was published claim `576b3de`. The four changed source files
below were copied byte-for-byte from Windows to an isolated local task workspace
on the owner-authorized Linux VPS. The systemd units used no network, zero swap,
4 GiB memory, at most three CPUs and bounded runtime; the two local target
folders and detailed logs remain private on the VPS.

- Linux `cargo test --offline --locked --release -p fdemailclassifier-core --lib
  shared_binding_ -- --test-threads=1`: **PASS, 6 tests**. Coverage includes
  seven role subsets, exact signed size/digest checks, missing and swapped cache
  files, duplicate/malformed/missing manifest records, limited budget rollback,
  sealed mutation and lease lifetime, changed sources, revoked and changed grants,
  wrong issuer/language, cross-candidate inputs, and a view retained across fork.
  The second signed candidate and changed grant were independently checked as
  valid before cross-candidate rejection.
- The same six tests with `--features
  llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch`: **PASS** with
  the pinned CPU engine. This checks feature compatibility; it does not connect
  the prepared object to native inference.
- Five existing focused Linux tests for authenticated manifest validation,
  atomic manifest binding, profiled retention, shared snapshot budgets and
  partial native preparation rollback: **PASS, 5/5**. Windows default/no-native
  `cargo test --offline --locked -p fdemailclassifier-core
  selected_manifest_binds_atomic_bundle_and_rejects_bad_records --lib`: **PASS**.
- `cargo fmt --all -- --check` and `git diff --check`: **PASS**.

An intermediate test build failed because a new test-only fork FFI needed a
local `allow(unsafe_code)`; after the scoped test-only correction it passed.
A later mixed-candidate fixture used noncanonical trailing whitespace and was
rejected before the intended check; it was changed to a separately signed
canonical manifest, after which all six tests passed. A first native-feature
build used a target directory whose CMake cache referred to the preceding task's
source directory and failed before tests; a task-specific target directory
resolved that build configuration error. No failed functional input was retried
unchanged.

An independent model session reviewed the candidate. It identified a fork
escape through a pre-fork checked view and the mixed-candidate fixture issue.
The implementation now provides no production file accessor, checks PID on
all checked-view methods, and tests the pre-fork view in the child. The reviewer
rechecked the corrected code and found no remaining concrete blockers; it did
not independently rerun the tests. The native bridge and actual-mail quality
remain unproven.

## Changed source SHA-256

These hashes match the bytes tested on Linux and the local working files:

- `crates/core/src/models/selected/manifest.rs`: `94cf3caf5d77bc2b9618a1143fbf1b5533cd817ce9cfeb6060485afe6bb0f3d7`
- `crates/core/src/models/selected/manifest/shared.rs`: `49fead90fe18690c9e475b44d0780a600230df190c01446bef4e22b9510ca51d`
- `crates/core/src/models/selected/tests.rs`: `aa9de67f176726fc44380b2706a480fc6a95106b33225243ac9867801009a56d`
- `crates/core/src/models/selected/tests/shared_binding_tests.rs`: `8a67fa1f7b3ba7e88795d3e9c733882619003da22e6654246b5e9b40b6e736e3`
