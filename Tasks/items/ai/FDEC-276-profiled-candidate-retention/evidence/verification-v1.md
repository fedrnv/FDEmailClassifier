# FDEC-276 verification: profiled candidate retention

Candidate base `bb741ce` on 2026-12-05; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The candidate file identities below are SHA-256 after LF normalization; the
13 product/test files and measurement script were independently compared with
the tested VPS copies.

| File | Normalized SHA-256 |
| --- | --- |
| `Tasks/items/ai/FDEC-276-profiled-candidate-retention/scripts/measure_synthetic_memory.py` | `52e94924f09d45645db8ef66c4c9aeb2924a762d430ddcbf3ed65368bab92296` |
| `bindings/python/README.md` | `9500f6edccf67136e1080281408e8b0435a9d4adbc8464fc2ed3d4a9d628d580` |
| `bindings/python/python/fdemailclassifier/_native.pyi` | `53089aef4e2e5350d0401d9bf25cdb51e21bd043e2d9199cd96db720132abd03` |
| `bindings/python/src/candidate.rs` | `9dca85f2ab52bedcfedc65d7180a61245c01affe771f34a62492a4ebf125c366` |
| `bindings/python/tests/test_bound_result.py` | `1936a5605d40e964b178f6d27975316adf4c5a7e051cf8f59d0e5cb050a2d5e9` |
| `bindings/python/tests/test_host_runtime.py` | `564fc2d61748d204250dd700bd3b03eefdabd781c84adfdebf407937b3c55562` |
| `bindings/python/tests/test_native_bundle.py` | `23863766a4c72458cef7ebd8751ac781989f4dca0bbb6a2a4edbeceb887246cc` |
| `crates/core/src/models/mod.rs` | `969023da67fe43bf1cf8089aa12afdfe4e4700f8c4fbcf1472e9d76bdc847157` |
| `crates/core/src/models/selected.rs` | `80965d3a5138525fde8d7ba02a005e53d02854cda5a6a393a785b2f32f3862bd` |
| `crates/core/src/models/selected/manifest.rs` | `5934a4c4be9e59dd972f089dc0f19e98a1287c3daca90bbf0180f51864eb7866` |
| `crates/core/src/models/selected/manifest/native_preparation.rs` | `ba9c70286ece2a4f5cc3301c2023add0ef14dccd065842553e3889cc56da7fff` |
| `crates/core/src/models/selected/profiled.rs` | `bd3542ccb3b52fa250e18ab368021b3f35d0043ff5bcea8a07f25c529c0c567c` |
| `crates/core/src/models/selected/tests.rs` | `7a90f594cb55ecf4e569f102263e6de2effd69c14f1b8911ed3589d4c55a935f` |
| `crates/core/src/models/tests.rs` | `f4ec4ae87664bc33691aad2b6606984503f112a9b6e3d6951f07c84bc4a54316` |

The new optional candidate profile is a nonempty subset of the existing three
roles. Omitted model files are opened with the existing no-follow/reparse
protection, size-limited, streamed and checked against the exact manifest
size and SHA-256; neither their bytes nor handles are retained. The candidate
keeps their checked identities separately from its selected immutable model
snapshots. All six metadata components are still snapshotted and validated.
Native staging requires a subset of the actually retained roles. The old full
candidate path and the default Python call remain full-profile. Snapshot budget
counts retained and staged model/metadata bytes, not OS page cache, transient
stream buffers, native contexts or total process memory.

Local focused verification:

- Windows: `cargo test --locked -p fdemailclassifier-core models::selected`
  passed 31 tests with three original-artifact tests ignored; the stream verifier
  negative/interrupt test passed separately. The focused profile and corruption
  tests were rerun successfully after the internal representation changes.
  `cargo test --locked -p fdemailclassifier-core --doc` passed one ordinary
  and 13 compile-fail checks. `cargo clippy --locked -p fdemailclassifier-core
  --all-targets -- -D warnings` initially rejected the oversized enum; boxing
  the partial variant corrected the candidate, after which clippy and the
  affected tests passed. No functional failure was retried unchanged.
- Windows Python: a `synthetic-fixtures` extension built from this candidate.
  `python -B -m unittest -v test_candidate test_native_bundle test_bound_result`
  passed 18 tests with three POSIX-fork tests skipped. After the internal
  representation changes, the affected candidate/profile and result-binding
  tests passed again against a rebuilt extension.
- Linux VPS: the corresponding `models::selected` test filter passed 32 tests,
  with three original-artifact tests ignored. A focused final-candidate run of
  `profiled_candidates_verify_all_files_but_retain_only_requested_models` passed.
  The initial Python suite passed 22 tests; the final rebuilt native extension
  passed the four directly affected profile, corruption, result-binding and
  technical-startup tests. All seven role subsets were exercised with both
  ordinary snapshots and shared Linux sealed snapshots; expanding a retained
  profile was rejected. Status/signature changes, omitted file corruption,
  unexpected size, oversized files, symlinks, interrupted/error streams and
  budget rollback were checked by the focused tests.
- Actual selected-worker startup was exercised on Linux using the existing
  random 15,676,512-byte technical GGUF and synthetic signed test documents.
  All seven profiles started in both snapshot modes. The fixture SHA-256
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`
  was verified again after testing. No trained weights, real mail or CUDA were
  used and no inference result or quality claim follows.

For an additional single-run measurement, the committed
`measure_synthetic_memory.py` started one, two and three roles in separate
Linux units, with the same small random GGUF for each role and shared sealed
snapshots. Each unit had a 1 GiB memory cap, zero swap, private networking
and two CPU quota. Reported MiB use 1,048,576 bytes:

| Roles | Candidate snapshot budget, bytes | Candidate cgroup current, MiB | Startup cgroup peak, MiB | Process peak RSS, MiB |
| --- | ---: | ---: | ---: | ---: |
| 1 | 15,687,208 | 23.55 | 75.41 | 96.12 |
| 2 | 31,363,720 | 38.56 | 132.03 | 147.13 |
| 3 | 47,040,232 | 53.55 | 188.27 | 197.91 |

The fixed metadata portion is 10,696 bytes; each retained technical model adds
15,676,512 bytes. These are warmed-cache single-run debug-extension observations,
not trained-model or complete-service sizing. Linux page-cache charging can
make RSS and cgroup measurements differ. Every unit recorded zero OOM and
memory-limit events. The source archive SHA-256 was
`b6d924dbe1f7deb57125da537457be97212716315bd93c83f457641c16b96868`; the
initial overlay `9d383afc7177093139befe0cc036196a6c7c7f97cc4cd2895454d0e7033d2b6e`
preceded the reviewed box, documentation and retained-slot changes. Final
candidate source identities are the table above, and all affected checks were
repeated. Linux build/test units and their private logs remain under the
owner-authorized VPS workspace; task-owned Windows transfer and temporary
package files and this task's newly created top-level extension outputs were
removed. No prior automatic-review-denied cleanup target was touched.

These checks do not authorize actual mail, qualify quantized-model accuracy,
validate production infrastructure, or close release and rights gates.
