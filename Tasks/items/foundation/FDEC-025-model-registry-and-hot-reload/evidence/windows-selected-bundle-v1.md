# Windows selected-bundle staging

Candidate based on published claim `8df0dc8010d42e43dc9fcedcd8561118e166f005`. `SelectedSnapshot::windows_for_native` stages the two provider models and base encoder into independently retained protected handles. The ordered construction drops already-created handles on failure. Each handle remains tied to its source identity and shared registry budget; the function does not issue inference admission or authenticate model-use authority.

Git blob identities under `crates/core/src/models/`: `selected.rs` `1af41cae05e3f1541758052d179d4598fe00bbdf`; `selected/tests.rs` `4c4c4e4bd8916ec5230ddac35fe43427ad7e8f85`; `mod.rs` `901241cf3dc773292c79722919880b3af2b255af`; `README.md` `d03916f2cd02bbbce69066f728551f2fd62a5f2a`.

## Verification

Windows local fixed NTFS, synthetic two-byte component models and synthetic classifier metadata. No actual model weights, real email, CUDA, or remote execution was used.

- `cargo test --locked -p fdemailclassifier-core windows_bundle_ -- --nocapture`: initial run one pass and one failure because the test compared canonical verbatim paths with non-verbatim directory paths. The test comparison was corrected to compare directory entry names. On the changed candidate, both tests passed.
- `cargo test --locked -p fdemailclassifier-core models::selected::tests`: seven passed, two original-material tests ignored. Role identity, immutable held handles across selection changes, individual lease and budget release, and third-file budget failure with cleanup and unchanged selection were checked.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp models::selected::tests`: seven passed, two ignored.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`, the same command with `--features llama-cpp`, `cargo fmt --all -- --check`, and `git diff --check`: passed. Feature-enabled checks used the existing pinned local llama.cpp source.

The initial failure and subsequent pass are retained here and do not alone establish task acceptance. Test-owned files are dropped by the fixtures; the failure test explicitly verifies no partial staged files remain. This is progress evidence only: current authority, actual-model inference, D003/D004 closure and release remain unverified.
