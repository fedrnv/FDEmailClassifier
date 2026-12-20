# Artifact manifest and detached signatures v1

The artifact manifest describes one release version and one target platform. It binds the expected C ABI and model container versions, source commit, build recipe digest, and the filename, kind, length, SHA-256, license evidence and public HTTPS URL of each artifact. Model entries also bind a distinct exact-artifact admission decision. An SDK can declare the model format it supports without bundling weights.

See the [JSON schema](../../schemas/release/artifact-manifest-v1.schema.json) and [synthetic example](artifact-manifest-v1.example.json). The example describes files containing the ASCII text `sdk` and `model`, with no newlines. Its source, recipe and evidence identifiers stand in for reviewed records. Each release operator must resolve the provenance and license/admission digests against independently approved records for the exact artifact. Verification checks the authenticated references and artifact bytes offline. The release operator controls the independent approval records and the lifecycle of the URLs.

## Sign and verify offline

Use the repository-pinned Rust toolchain and the crate's lockfile. The CLI accepts these arguments after `cargo run --manifest-path scripts/release/Cargo.toml --locked --offline --`.

```text
sign   MANIFEST ASSET_DIR SEED_FILE NEW_SIGNATURE PLATFORM ABI MODEL_FORMAT
verify MANIFEST ASSET_DIR TRUSTED_PUBLIC_KEY SIGNATURE PLATFORM ABI MODEL_FORMAT
```

For the synthetic example, use the expected values `x86_64-pc-windows-msvc fdec-c-abi/1 gguf/3`. Select the expected platform, ABI and model format independently of the manifest. Each compatibility identifier pairs a lowercase contract name with its positive format version. Public HTTPS URL paths end with the exact artifact filename. The v1 URL profile uses a lowercase DNS hostname and a simple absolute path with no authentication, query string, fragment, port, or escaped characters. URL reachability is outside the offline check.

The seed file contains a raw 32-byte Ed25519 seed. The verifier takes a separately provisioned raw 32-byte public key from a trusted source, and the detached signature file contains 64 raw bytes. The message is the UTF-8 bytes of `fdec-artifact-manifest/v1`, one zero byte, then the original manifest file bytes, including any final newline. Publish or transfer the original bytes with the detached signature. Signature verification uses strict Ed25519 before interpreting the manifest.

Run the commands in operator-controlled storage with stable files and trusted parent directories. The asset directory is flat. Asset filenames are lowercase ASCII and unique, and must be regular files. Signing verifies the manifest and contents before creating the signature. The output directory must support hard links. The signer writes and syncs a sibling temporary file and links the completed signature into a new output path. An existing output is preserved. After a process interruption, the operator can remove its abandoned `.tmp` file from the controlled output directory. Commands return a nonzero exit status on errors.

The example and offline checks use synthetic assets and keys. Production key provisioning, release authorization and publication are separate operator actions. The existing [FDUpdate staging contract](fdupdate/README.md) tracks release approval and publication inputs under `fdec-fdupdate-manifest/v2`. Its publication integration is handled separately.

```text
cargo test --manifest-path scripts/release/Cargo.toml --locked --offline
```
