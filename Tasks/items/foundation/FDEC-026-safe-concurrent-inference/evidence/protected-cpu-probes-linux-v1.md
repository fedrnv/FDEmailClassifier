# Linux follow-up for protected synthetic CPU probes

Source candidate: published `fa1f1e9`; the archive SHA-256 was
`51acff5a54d59857d5efcefaf6975f308cdec65006d8c4376ed36e8e967a8555`
on both Windows and the authorized Linux VPS. This supplements the Windows
evidence in `protected-cpu-probes-v1.md`; that earlier record remains unchanged.

The first Linux build failed before tests because the reused CMake target cache
was bound to a different source path. Using a separate target directory, the
same fixed random-weight technical GGUF and public synthetic signed fixture,
`cargo test --locked -p fdemailclassifier-core --features llama-cpp
signed_snapshot_components_start_selected_cpu_runtime -- --ignored
--test-threads=1` passed one test. Under the repository's retry rule this Linux
attempt is recorded as **FLAKY after an infrastructure failure**, not as a
standalone acceptance result. The Windows test and review remain as recorded.

The test exercises native provider probes with prepared prompt descriptors,
an encoder probe compared with the existing CPU reference, and the previous
runtime startup, lease and failure checks. The limits in the Windows evidence
still apply: fixed synthetic inputs, identical random roles, 32-versus-1024
feature mismatch, no full selected-runtime classification, no trained weights
or real mail, and no model, rights, mailbox or release admission. The existing
Linux source and cache were preserved; the new isolated source archive and
target directory are retained for audit.
