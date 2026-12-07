# FDEC-313 offline registry smoke

Published `c65e259` supplies the isolated offline registry staging utility and
smoke. It copies a fresh registry index and only `.crate` archives whose
SHA-256 values match the pinned diagnostic `Cargo.lock`; it does not reuse
previously extracted Cargo registry source. Unsupported dependency sources,
duplicate or malformed lock entries, unsafe files and checksum mismatches are
rejected. Independent review identified the need to compare the copied index
between the two eventual builds and to test the intended feature set; both are
part of the build candidate and this smoke respectively.

The source archive, smoke script and registry module SHA-256 values were
`f4993954cb983252d0663590ea8646c9b8e20034275a0d92ea172ab47d9d62cf`,
`61bfdefaf428782590e36056cee0776b85a99bb3be06f5bacc8fc19eab84b623`, and
`18c01f8627606b64fc5c2d9920c9bac5751af5d093c3c5dd686322723aa4e1a6`.
The isolated `fdec313-offline-registry-smoke-v1` unit completed successfully
with the intended core feature set and `cargo metadata --offline --locked`:
74 locked crate archives, 87 copied index files and 78 resolved packages. The
unit's invocation ID was `43bac9693c0a4f7bbbe3178894829880`, terminal cgroup
was empty and summary SHA-256 was
`948aff5bca5924e2e8fd7cb44fd3403262fd21b8a5a019d4250213c5aeaaa50c`.

This verifies offline dependency staging and metadata resolution; it is not a
completed compile, selected-model test, model-use grant or release check.
