# FDEC-023 email preprocessing checkpoint

Candidate base: `44f8eaf` (the published FDEC-023 claim). Windows and the
owner-authorized Linux test host used matching SHA-256 source identities:

| File | SHA-256 |
| --- | --- |
| `Cargo.lock` | `028854c3675b28101501a58d5717b945bf48628ce88635831621f75c86761968` |
| `crates/core/Cargo.toml` | `98ec75a8772a72f9fadb9203298762f977dcb6a9e20be12c715d12aed9e43bf3` |
| `crates/core/src/lib.rs` | `7862216181422f0d852702a2a1de82df6d465f8cf8e02031dbebcd031a653a08` |
| `crates/core/src/email/mod.rs` | `f9acaad3b69b68d608006217dabb125cba9539bfea0a6c8352c6b488c81a1518` |
| `crates/core/src/email/visible_html.rs` | `8b447fe0626024a435ad07e8e581c1f26172663fc50439948eaeed425bfc4d4a` |
| `crates/core/src/email/tests.rs` | `7f1f39844867e0e992e5f08ae661e538b3183d6f6e95bc9c715224a49f9db93d` |
| `crates/core/src/email/normalization-fixtures-v1.json` | `c4d40aa2e1c707b6e524267c32049e51f1a74df5c8a8783226437884464a7e84` |
| `crates/core/src/email/README.md` | `b657989479bb76ad7c5070d617a9046ad78c4b345625c61b99f609a343904708` |
| `evidence/verify-training-parity.py` | `90ddf9887e7160ab8c3eca1b42f014b0ae05bfde51ac0ef153108b40afdf3e49` |

The module accepts bounded raw MIME or explicitly plain/HTML fields, returns
only subject/body and truncation flags, and does not execute or return
attachment or nested-message content. It applies Unicode 16 NFC and collapsed
whitespace. Duplicate critical headers, malformed transfer encoding, unsupported
charsets and structural limit violations reject with static errors. HTML is
tokenized as inert data, omitting selected hidden elements and attributes; it
does not interpret CSS or remove personal information.

Windows x86-64, Rust 1.98.0 and CPython 3.14 / Unicode 16:

- `py -3.14 -B Tasks/items/foundation/FDEC-023-email-preprocessing-and-limits/evidence/verify-training-parity.py`:
  PASS, four shared synthetic fixtures against the accepted Python training
  normalizer. This is representative parity, not a proof for all malformed input.
- `cargo test --locked -p fdemailclassifier-core email`: PASS, eight focused
  tests, including malformed MIME, encoded attachments, nested mail, Japanese
  charset, HTML, truncation and part/header/line limits.
- The complete default core suite passed (25 unit and two documentation tests)
  before the final test-only encoded-nested, HTML MIME and depth extensions;
  the eight focused tests passed again after those extensions.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo check --locked --workspace`, `cargo fmt --all -- --check` and
  `git diff --check`: PASS. The Windows `llama-cpp` email tests also passed.

On Ubuntu 26.04.1 x86-64 and Rust 1.98.0:

- `cargo test --locked -p fdemailclassifier-core --features llama-cpp email`:
  PASS, eight tests.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp synthetic_cache_candidate_loads_before_atomic_activation -- --ignored`:
  PASS using the existing random-weight technical GGUF, confirming the registry
  and CPU backend still load together after adding preprocessing.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`
  and `cargo check --locked --workspace`: PASS on the same implementation.

Direct dependencies are pinned: `mail-parser` 1.0.3 (Apache-2.0 OR MIT),
`html5ever` 0.38.0 (MIT OR Apache-2.0) and `unicode-normalization` 0.1.24
(MIT/Apache-2.0, Unicode 16.0.0). `encoding_rs` 0.8.44 is a transitive
dependency with an additional BSD-3-Clause obligation. Cargo.lock records the
complete graph. This is a local development inventory, not release packaging
or a complete distribution license audit.

No real email, attachment, trained weight, key or private consent data was
used or committed. The result remains untrusted input for the future prompt
layer. No classification quality, production admission, FDFiles integration,
real-mail processing or release is claimed by this checkpoint.
