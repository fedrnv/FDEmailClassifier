# FDEC-290 verification clarification

This supplements the immutable [verification-v1.md](verification-v1.md).
After the tested candidate `15a2e12851dd72a44f5edb90ccd1a6b7c616e7d8`, one
documentation comment in `crates/core/src/inference/mod.rs` was corrected:
the derivative path can use an explicitly provisioned private tuple, while its
default remains unqualified. The changed file's LF-normalized SHA-256 is
`ff26d16d360ae59ceef5e9d840b0328e0889dd558ca63c171a54c6717c9cfb63`.
No executable code, test, build input, fixture or private artifact changed;
the technical results and limitations in verification-v1 remain applicable.
