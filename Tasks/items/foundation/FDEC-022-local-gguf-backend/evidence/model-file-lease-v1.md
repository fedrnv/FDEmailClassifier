# FDEC-022 model file lease checkpoint

Candidate base: `ef46d5ecc51683ba640eef36e5d91e16329edea6`. The opaque
admission token now carries an open file handle, retained by the native model
until after native cleanup. The loader compares the identity of that handle to
the separately opened path and rejects missing, non-regular or mismatched files.
On Windows it obtains 128-bit file IDs and volume IDs from
`GetFileInformationByHandleEx`; on Unix it compares device and inode numbers.

Local verification on Windows x86-64, Rust 1.98.0 and MSVC 19.44.35230:

- `cargo test --locked -p fdemailclassifier-core`: PASS, 11 unit tests and
  two compile-fail documentation tests.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp inference`:
  PASS, four tests; the explicit technical-model test was run separately.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp cpu_load_tokenize_and_generate_deterministically_on_technical_model -- --ignored`:
  PASS with the locally generated random-weight fixture whose SHA-256 is
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.
  With the test file opened using Windows `FILE_SHARE_READ`, write and delete
  access were denied after the admission token was dropped and allowed again
  after the loaded model was dropped. No write or delete was performed.
  Tokenization and deterministic CPU generation also passed.
- A different opened file paired with the model path is rejected; missing and
  malformed model paths are rejected. `cargo clippy --locked -p
  fdemailclassifier-core --all-targets --features llama-cpp -- -D warnings`
  and `cargo fmt --all -- --check`: PASS.

The first feature build revealed that the standard Windows metadata file-ID
methods are unstable in this toolchain; the implementation uses the Win32
file-ID call instead and the checks above passed. No real model, emails or
credentials were used or published. The synthetic invalid file was removed by
its test; the existing technical fixture and llama.cpp source remain outside Git.

This is not a production admission implementation. A registry must verify
rights, integrity and compatibility, open the exact verified object with
platform-appropriate immutability and path protection, and only then issue a
token. A generic read-only open or an inode comparison alone does not provide
that guarantee. Unix immutability and native loading are not qualified here.
No production model, GPU capability, FDFiles deployment or release is claimed.
