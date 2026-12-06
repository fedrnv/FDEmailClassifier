# FDEC-298 second build attempt

The v2 isolated preparation completed. Both default and private test binaries
and the ordinary library compiled, but the build verifier then rejected the
ordinary `.rlib`: Cargo had created the expected two hard links, one in
`release/deps` and one in `release`. The verifier incorrectly required one
link. The build unit ended `failed`, exit status 1, with no build attestation
and before its technical tests or selected-model inference. Its marker, source,
targets, logs and private stderr are preserved under
`/root/fdec298-context-20261206-v2`.

A separate isolated, bounded diagnostic ran the retained v2 private test
binary only on hash-checked random technical fixtures. The 768/769 generation
reservation and 1280/1281 tokenizer boundary test and the synthetic shared
fallback/guard-error route test both passed. The preflight verified protected
source and binary before and after, returned exit 0 and saved its private
report and logs. It did not run the selected model or constitute the v2 build
unit's acceptance.

The changed candidate verifies the ordinary library as a regular root-owned
file with exactly two links to the explicitly checked paths and the same inode;
it does not alter either link or its target. A separate v3 private root and
unit sequence keep this correction and its results distinct from the failed
attempt. No unchanged failed model inference is retried.

Before v3, `test_normal_library.py` ran in another isolated unit against the
retained Cargo artifact and an owned synthetic fixture. It accepted the exact
two-link pair and rejected a third link, returning exit 0. The small synthetic
fixture remains in the protected v2 directory; no existing link was removed.
