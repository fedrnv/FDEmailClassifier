# FDEC-271 verification

Implementation base `0957a58`. FDTasks developer policy 5.7 SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`; native task admission remains qualified as 5.6. Tests used Windows and the owner-authorized Linux VPS with synthetic inputs, public signatures and a random technical model. No hosted acceptance tests, CUDA, real mail, trained weights, deployment or redistribution were used.

## Outcome and boundaries

Explicit 64-bit Linux `SelectedRegistry::with_shared_linux_model_snapshots` and Python `prepare_candidate(..., shared_model_snapshots=True)` stream each complete GGUF into a sealable anonymous file. Exact length is checked, write/resize seals are applied and verified, then the sealed bytes are hashed against the expected identity before a read-only mapping is exposed. Native preparation retains the same descriptor lease and does not create or reserve a second model copy. The three original candidate models and all metadata remain retained and signed observation and profile checks remain unchanged. Other platforms reject the opt-in; omitted/false retains the previous API and storage behavior.

The shared file, mapping and reservation remain alive while needed; the mapping is released before its protected lease and the file closes before its final reservation is released. This reduces counted snapshot duplication; actual process and cgroup peak RAM, quality, latency and production sizing remain unmeasured. No model identity guards were relaxed, no quantized candidate was admitted, no real-mail authority or distribution was established, and no integration was performed. No pruning was performed.

## Verification

| AC | Local check | Result |
| --- | --- | --- |
| AC-01, AC-02 | Linux `cargo test --offline --locked -p fdemailclassifier-core shared_linux --lib -j2` | PASS: three tests. Exact byte views and hashes, seven staged profiles with no extra reservation, source modification, rejected file writes and truncation, candidate dropped before retained native lease, malformed lengths, read errors, hash and budget failure with rollback. |
| AC-01, AC-03 | Linux same command with `profiled_native_snapshot` filter and Python `python -B -m unittest -v test_native_bundle test_host_runtime` | PASS: two Rust tests and 13 Python tests, two native-fixture skips. Existing default and explicit shared mode remain distinct. |
| AC-02, AC-03 | Linux `cargo test --offline --locked -p fdemailclassifier-core models::tests --lib -j2`, and updated `python -B -m unittest -v test_native_bundle` | PASS: 16 Rust and six Python tests. The fork boundary ran for both old and shared storage modes; child use was rejected and parent use preserved. Python may warn that fork after threads can deadlock: this bounded check does not qualify arbitrary fork use. |
| AC-01, AC-03 | Linux offline native CPU/synthetic build, `python -B -m unittest -v test_host_runtime.HostCpuFixtureTests.test_shared_linux_models_start_all_cpu_profiles` | PASS: all seven profiles start with one retained reservation per model on actual CPU engine. The random 15,676,512-byte technical GGUF SHA-256 is `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`; it is not a trained classifier. |
| AC-02, AC-03 | Windows `cargo test --offline --locked -p fdemailclassifier-core models::tests --lib` and profile filter; normal and synthetic Python wheels with `python -B -m unittest -v test_native_bundle test_host_runtime` | PASS: 12 and two Rust tests; each Python run 13 tests, three platform/native skips. Explicit Linux-only mode fails closed. Normal module has no `_synthetic_` exports. The Windows fork test is platform-skipped; its later Linux extension did not alter Windows behavior. |
| Static | Windows and Linux core clippy `--all-targets --features synthetic-fixtures -- -D warnings`, Windows Python clippy, strict mypy, both Rust format checks and `git diff --check` | PASS. |

Linux ran in private-network bounded systemd units `fdec271-linux-v1-20261205`, `fdec271-linux-cpu-v1-20261205` and `fdec271-linux-fork-v2-20261205`. The source archive, initial normalized overlay, initial runner, CPU runner and changed fork runner SHA-256 values were respectively `3a065252890d604092771122effc5130d36e9e19bf29878959e832a0ff6eaa57`, `1692f2b469ea6944324f05fcdbcf94902bf58af310dd7359aba33ff49624a461`, `7a0df083a9b956ed37c154c39005cc4b2cccac079f37a88a7b2008e856037801`, `94d92884e09056993906055c91eb484a86dcaa9b1449fd24f00c862f497aca15` and `3893fb051868f8684b526d00d1e3cef167178a500e0db69faa6938d865c769ce`. After the initial tests, the fork test was extended to cover the shared mode and the changed file was reverified and the affected test module rerun. CPU code inputs were unchanged. The CPU build used pinned llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`, without CUDA or Vulkan. Wheels are local test artifacts, not releases.

## Windows wheel SHA-256

- synthetic: `35e35e11808f68c9e61ad5ebddb0beff0e11139f6920b76432b1c97322fd23d9`
- normal: `2a9bcff515d21d265c8fccf1143f4e06276cde5dafbf867f730be4c99df8b8f0`

## Normalized source SHA-256

- `bindings/python/README.md`: `fbe636b39657ae0016ef631ba25e033f8b36ea93eeedcb21407436d016c747d6`
- `bindings/python/python/fdemailclassifier/_native.pyi`: `8246af916fb5c988bd14d122bcd4c174c810cbb90181a46f756b873b7bd58ec7`
- `bindings/python/src/candidate.rs`: `9d6355f8ee1ccd334b8cecbaf9661130de195f75a903e5edcc48b87d82e967de`
- `bindings/python/tests/test_host_runtime.py`: `e1df4acaf89fe97a01d53691b00a30adb1c1a90cf7c882454aaebbcd70e7cb8c`
- `bindings/python/tests/test_native_bundle.py`: `2174e23af4941a72b06dd500ef51e5b49c95b6fdab1e5a0ba5655d48bb99d82b`
- `crates/core/src/models/mod.rs`: `c6aa5b00d101a359da5273773ac1fdc4c5d16712d866334f90ff27e119d91aec`
- `crates/core/src/models/sealed.rs`: `32c96992d5dd8e786282960b8a73a5e5a5578992033d232029325646432e2698`
- `crates/core/src/models/selected.rs`: `7da5b952fed1ee30fa17213a63b9bdb0f7e870b5c61407d25275e90774a4dd2e`
- `crates/core/src/models/selected/tests.rs`: `112d4e07efe395201551b5c57562b6ee19d034e5920ffd98528e8b34b40010db`
- `crates/core/src/models/tests.rs`: `be2809fbd48b8c3bb55ca72fe98e576c7eda308de9202fcce4365a06de5796df`
