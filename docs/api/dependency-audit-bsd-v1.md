# Exact BSD-3-Clause package license review

FDEC-258 records a bounded license review of five exact crates used by the
current locked graphs or the preserved FDEC-025 candidate. The original FDEC-003
inventory remains historical. This document does not approve any other package,
version, source, model, dataset, artifact or external distribution. FDEC-047's
complete supply-chain review and the distribution gate remain open.

Each crates.io package archive was checked against the checksum in the candidate
`Cargo.lock`; each notice below was compared byte for byte with that archive.
The cached packages are unmodified. The table records the archive SHA-256, not a
claim about any separately built artifact. `encoding_rs` and `subtle` are also
present at these versions in the published baseline; the two dalek crates are
candidate-only until separately accepted in their consuming task.

| Package | SPDX terms in package manifest | Registry archive SHA-256 |
| --- | --- | --- |
| [encoding_rs 0.8.44](https://crates.io/crates/encoding_rs/0.8.44) | `(Apache-2.0 OR MIT) AND BSD-3-Clause` | `89253175e704ab869b04f9db224d38630e0211a53841a79181deae0889e169f5` |
| [subtle 2.6.1](https://crates.io/crates/subtle/2.6.1) | `BSD-3-Clause` | `13c2bddecc57b384dee18652358fb23172facb8a2c51ccc10d74c157bdea3292` |
| [ed25519-dalek 2.2.0](https://crates.io/crates/ed25519-dalek/2.2.0) | `BSD-3-Clause` | `70e796c081cee67dc755e1a36a0a172b897fab85fc3f6bc48307991f64e4eca9` |
| [curve25519-dalek 4.1.3](https://crates.io/crates/curve25519-dalek/4.1.3) | `BSD-3-Clause` | `97fb8b7c4503de7d6ae7b42ab72a5a59857b4c937ec27a3d4539dba95b5ab2be` |
| [target-lexicon 0.12.16](https://crates.io/crates/target-lexicon/0.12.16) | `Apache-2.0 WITH LLVM-exception` | `61c41af27dd6d1e27b1b16b489db798443478cef1f06a660c96db617ba5de3b1` |

## Preserved upstream texts

Paths are relative to `docs/api/dependency-notices/`; hashes are SHA-256 of
the unmodified bytes in the corresponding registry archive.

| File | SHA-256 |
| --- | --- |
| `encoding_rs-0.8.44/LICENSE-APACHE` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `encoding_rs-0.8.44/LICENSE-MIT` | `3fa4ca83dcc9237839b1bdeb2e6d16bdfb5ec0c5ce42b24694d8bbf0dcbef72c` |
| `encoding_rs-0.8.44/LICENSE-WHATWG` | `838118388fe5c2e7f1dbbaeed13e1c7f3ebf88be91319c7c1d77c18e987d1a50` |
| `subtle-2.6.1/LICENSE` | `d1fc1bc0d155df60b2e7705b6b2ae02a05c96f948e1cec6e2fb86360b09f346b` |
| `ed25519-dalek-2.2.0/LICENSE` | `7a313964a6e050794d2ad57f4863c11f6bbe055c0ae6ce2cf3b9fc45150bada3` |
| `curve25519-dalek-4.1.3/LICENSE` | `cca0bd3c4fcdba74145ef9d49c62337e2c9fbf9368288f11d0547f1b0273219f` |
| `target-lexicon-0.12.16/LICENSE` | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` |

The curve25519 notice includes an additional Go Authors notice, which must be
retained along with the rest of the file. The encoding_rs expression requires
the WHATWG BSD terms as well as a choice of Apache-2.0 or MIT; this review
selects Apache-2.0 and preserves both alternatives and the WHATWG notice.

## Decision and limits

The recorded BSD-3-Clause terms permit use and redistribution alongside this
project's Apache-2.0 code subject to their own conditions. Source distributions
must retain the applicable copyright notices, conditions and disclaimers; binary
distributions must reproduce them in the accompanying materials. Do not use the
copyright holders' or contributors' names for endorsement without permission.
Retain all applicable Apache notices and satisfy its conditions as well. This
review concerns unmodified packages in a prospective project source or binary
distribution; a release must independently verify its complete actual graph and
ship the required notices. No distribution is authorized by this decision.

`target-lexicon` is a Python binding build dependency, not an inference model.
Its Apache-2.0 terms with LLVM exceptions are compatible with the project's
Apache-2.0 code. Retain the bundled license and applicable notices; assess the
exception against the actual distribution rather than assuming it always
removes Apache notice obligations. See the [LLVM license framework](https://llvm.org/docs/DeveloperPolicy.html#new-llvm-project-license-framework).

`deny.toml` permits BSD-3-Clause only for the four listed name/version pairs and
the LLVM-exception expression only for the listed target-lexicon version.
The configuration alone does not authenticate package origin or check the whole
supply chain. The lockfile's registry source and archive checksums are required
for the reviewed identities, and changed package content or version needs a new
review. Other transitive dependencies still require their own documented audit.
