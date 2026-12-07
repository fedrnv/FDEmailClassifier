# FDEC-313 diagnostic source verification

Before the selected comparison build, the entire private diagnostic source
copy was compared against the previously pinned public base and overlay
archives, with exactly the three separately pinned FDEC-313 transformations.
The verifier rejects changed, extra or missing files and directories, archive
links and duplicate paths, and traversal errors. The containing root and
source directory are root-private. This check does not freeze the tree against
a concurrent trusted-root writer: the build must repeat it before and after.

Local synthetic archive/tree checks passed, and independent read-only review
confirmed the three transformation hashes against the published overlay. The
published verifier at `7fca05a` and launcher at `3975e79` had SHA-256 values
`9a510c73224baec5e276de5cba78a732c92dd65a40f3d2aba7c14e693b17da5f` and
`b484ef0f51c2f06a6ba9220981e6cf80c7480167c99ffbfa1471aec909d64f97`.
The isolated `fdec313-source-verify-v1` unit completed successfully on the
authorized VPS, comparing 3024 files and 638 directories. Its invocation ID was
`dff2edc63d5c4a7698fb720b6f677581`, with empty terminal cgroup; summary
SHA-256 was `a024bdf64fd7b61a2bbb81764d9d698f196fc627d290715b87a4926bb8d1bfb7`.
This verifies diagnostic source consistency, not model rights or inference.
