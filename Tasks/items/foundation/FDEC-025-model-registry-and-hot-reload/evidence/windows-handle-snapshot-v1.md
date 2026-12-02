# Windows handle-backed snapshot checkpoint

Candidate based on claim `0029f562ecbf45e1f735207618bcb955fb105058`. A
verified in-memory snapshot can be copied to a new, exclusive delete-on-close
file on a fixed local NTFS volume. Its protected DACL is created atomically for
the current user and LocalSystem. The opened object is checked again for local
volume and NTFS before writing; its contents and length are rechecked after
writing. Only a read-only, non-inheritable handle is retained, and the staged
byte count is reserved against the existing registry budget until the last
library-managed lease closes. This does not create an inference admission token.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- `cargo test --locked -p fdemailclassifier-core
  exclusive_snapshot_is_read_only_handle_backed_and_deleted_on_last_close`:
  PASS on local NTFS. A synthetic snapshot's actual DACL matched the protected
  descriptor. Read/write reopening, deletion and rename by name failed; the
  retained handle rejected writes, resizing and attempted write-access
  escalation. A C runtime `FILE*` created from a duplicate read the expected
  bytes. The file stayed unavailable by name and its reservation remained held
  across a retained lease, then disappeared and released its reservation after
  the last lease closed. An invalid directory, UNC path and exhausted budget
  were rejected without changing the existing snapshot.
- `cargo test --locked -p fdemailclassifier-core models`: PASS, 18 tests and
  two explicit original-input ignores, before the final file-attribute change;
  the directly affected Windows test was rerun and passed after that change.
  `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS. The synthetic
  staged file was deleted automatically; reusable build output remains local.
  No CUDA check, real mail or trained weights were used.

Git blobs in order: `crates/core/src/models/mod.rs`
`296668e5c871d3f7a0f8a6d43e75654d885d14dd`, `windows_snapshot.rs`
`3d0cfd7f6e1436ff13ea681fd08ad356c2f81fac`, and models `README.md`
`39e4077514754292d649b1d4081c0a77926e63b7`.

The pinned native loader currently opens by path; this exclusive handle has
not yet been connected to the native model loader. The tested CRT read is not
a model-inference test. The consuming native adapter must retain the lease
through the lifetime of every duplicate handle and mapping, reset the shared
file position and serialize loading. Registry budget is not a complete process
memory cap and the file still needs physical disk space. Current consent, model
rights, actual-model qualification, FDFiles integration and release remain open.

Windows sharing and delete-on-close behavior are documented by Microsoft in
[CreateFile](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew)
and [DuplicateHandle](https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-duplicatehandle).
