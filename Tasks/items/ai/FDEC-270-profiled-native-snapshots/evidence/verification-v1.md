# FDEC-270 verification

Implementation base `43cf6c882a3f22759d196413a6c42eeabccd27b8`; FDTasks developer policy 5.7 SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`. Native task admission remains qualified as 5.6. Windows and the owner-authorized Linux VPS used synthetic inputs and public test signatures. No hosted acceptance tests, CUDA, trained weights, real mail, deployment or redistribution were used.

## Outcome and limits

The complete signed candidate remains authenticated and retained. The protected native preparation now creates copies only for the chosen nonempty model roles, with an explicit identity comparison for every staged copy. Omitted or `None` Python `model_roles` retains the full default. A run can use any nonempty subset of staged roles; an unstaged requested role is rejected before any loader is called. Existing profile binding, resource reservations and ownership checks remain in force.

The accounting checks measure protected snapshot reservations, not complete service RSS. They do not establish classifier quality, admit Q8/Q4 model identities, authorize real mail or distribution, or connect FDFiles. Original models and complete verified candidate snapshots are still retained. No pruning was performed.

## Verification

| AC | Local check | Result |
| --- | --- | --- |
| AC-01, AC-03 | Windows and Linux: `cargo test --offline --locked -p fdemailclassifier-core profiled_native_snapshot --lib` | PASS: two tests per system. Seven profiles, exact protected identities, quota per selected copy, all 49 staged/requested subset relations, retained candidate and rollback on partial quota failure. |
| AC-02, AC-03 | Windows and Linux: same command with `observed_native_preparation` and `opaque_native_bundle` filters | PASS: two and one tests per system. Existing signed observations, protected handles and exclusive ownership remain checked. |
| AC-02 | Windows Rust native CPU `signed_snapshot_components_start_selected_cpu_runtime` ignored fixture test with `llama-cpp` feature | PASS: random technical GGUF, mismatch rejected before any loader call and staged superset can start a subset. |
| AC-01, AC-02, AC-03 | Windows native CPU/synthetic wheel: `python -B -m unittest -v test_host_runtime.HostCpuFixtureTests` | PASS: one test with all seven profiles, per-role native-copy accounting, mismatched start rejection, subset startup and release. The random 15,676,512-byte technical GGUF has SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`; it is not a trained classifier. |
| AC-01, AC-03 | Windows synthetic wheel: `python -B -m unittest -v test_native_bundle test_host_runtime test_bound_result` | PASS: 18 tests, three platform/native-fixture skips. |
| AC-01, AC-02, AC-03 | Linux sealed-snapshot synthetic build and the same three Python modules | PASS: 18 tests, one native-fixture skip, including POSIX fork guards. Python warned that forking a multithreaded process can deadlock; these bounded tests do not qualify general fork use. |
| AC-01, AC-03 | Windows normal wheel: `python -B -m unittest -v test_native_bundle test_host_runtime` and assertion no `_synthetic_` module exports | PASS: 11 tests, two platform/native-fixture skips; no synthetic module exports. |
| Static | Offline core and Python clippy with `-D warnings`, strict Python mypy, both Rust format checks and `git diff --check` | PASS. Windows `cargo check` and `runtime::selected::tests` also passed (18 passed, one pre-existing ignored fixture). |

The first Python suite exposed a test lifetime bug: a completed thread retained exception tracebacks referencing the prior candidate. Clearing those references and collecting after asserting resource release corrected the test; the revised suites passed. Linux ran under `fdec270-linux-synthetic-20261205` with private network and bounded resources; its source archive, normalized overlay and runner SHA-256 respectively were `70309dc4ca8c85d2b07e0beff258abf4eae9c61cedd55d7bce48eccc46cdae5a`, `40ba9ca264e762eff1fcafc6f92ef2b78a0769da37a178844a5bfc92c063b851`, and `b5671d7b12741d390f8dc6a50437d4190962bd189c0421250d909dc058f08dae`; each modified source hash was independently verified before building. The native wheel used pinned llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`, without CUDA or Vulkan. Wheels are local test artifacts, not releases.

## Wheel SHA-256

- synthetic: `d202b8cbf6e3ca5ad9b98a26f4c74dc4ecc1eea28a9feda497bcabcaf5ea01a1`
- native CPU and synthetic: `4b5b57426b082770ed8ec5d9e1cf8d14466e99248f24496cbbca0faf19273671`
- normal: `7aa28d0f0648070a319ae7f11204dcb1fdffc019b4c166d5cde1f3fe7aa0a1fc`

## Normalized source SHA-256

- `bindings/python/README.md`: `afbda52920c89395fb21357c060559b45b531f18b6bcc8ae48ad44c50459405a`
- `bindings/python/python/fdemailclassifier/_native.pyi`: `2fdc158e8fd9755a1f1c21d028f08454525c9ee4ecd0c97da7abd87b33b40b51`
- `bindings/python/src/candidate.rs`: `689af5fe9702b1e609e7e6810386ad965c4447ff474260d53603e1435cc62640`
- `bindings/python/tests/test_host_runtime.py`: `b14a19933c7167d3133b2c0fe0ce511aa7f3bfb22ed59f10354172cb33a526bc`
- `bindings/python/tests/test_native_bundle.py`: `c74267dd1d1abb969b1e58182d42e2930679a09913b8af3055f4e3a5b3c5d4e4`
- `crates/core/src/models/selected/manifest/native_preparation.rs`: `ad7b8487f7b9db90383f514f6b32967333f6b9a398071e583fd0fe230bf418f5`
- `crates/core/src/models/selected/tests.rs`: `0ddd00d0342f53717d9f9e8cb69e14dbc2c21a71f223e60c07e16051ada5840f`
- `crates/core/src/runtime/selected.rs`: `33351f94d53668717ad6a88679dbe610b8cb632e4450c106f892b5c692ec3624`
- `crates/core/src/runtime/selected/tests/observed_native.rs`: `464b5e9a4fdf3f677f79cc45f61138a459265f81d9cbbe6e60e3c6ca7c504895`
