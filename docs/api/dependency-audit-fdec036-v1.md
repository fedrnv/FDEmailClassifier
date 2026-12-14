# FDEC-036 REST transport dependency audit

Cargo.lock pins the 29 crates.io additions below. Each archive SHA-256
matched its registry checksum in the candidate lock. All existing external
lock entries are byte-equivalent as parsed records to the published FDEC-328
dependency baseline. Packages are unmodified. License strings come from each exact
archive manifest. The adjacent dependency-notices directories preserve the
license, copyright and third-party notice files found in those archives.

For Apache-2.0 OR MIT packages, retain the supplied notices and elect
Apache-2.0. Retain the MIT or Apache-2.0 notices for single-license packages.
matchit requires both MIT and BSD-3-Clause, including its HttpRouter notice.
These terms permit local use and compatible redistribution subject to their
conditions. The root Cargo-deny policy admits matchit 0.8.4 through the exact
[FDEC-328 exception](dependency-audit-fdec328-v1.md). External release
requires separate approval.

Axum 0.8.9 uses only the http1, json and tokio features. Tokio 1.54.2 supplies
the runtime and network listener. The lock contains their resolved transitive
dependencies and retains Cargo's official registry checksums.

| Package | Archive SPDX expression | SHA-256 |
| --- | --- | --- |
| [atomic-waker-1.1.2](https://crates.io/crates/atomic-waker/1.1.2) | Apache-2.0 OR MIT | 1505bd5d3d116872e7271a6d4e16d81d0c8570876c8de68093a09ac269d8aac0 |
| [axum-0.8.9](https://crates.io/crates/axum/0.8.9) | MIT | 31b698c5f9a010f6573133b09e0de5408834d0c82f8d7475a89fc1867a71cd90 |
| [axum-core-0.5.6](https://crates.io/crates/axum-core/0.5.6) | MIT | 08c78f31d7b1291f7ee735c1c6780ccde7785daae9a9206026862dab7d8792d1 |
| [bytes-1.12.2](https://crates.io/crates/bytes/1.12.2) | MIT | 776dfebd015e2d8732c684a2c71003674ccb49457b539b9e82151ba38e96dd7c |
| [futures-core-0.3.34](https://crates.io/crates/futures-core/0.3.34) | MIT OR Apache-2.0 | 92d699e522242e69e3003b94ecc1f960f3a5e015aa7c5d7486e65ad01dd94f5e |
| [futures-task-0.3.34](https://crates.io/crates/futures-task/0.3.34) | MIT OR Apache-2.0 | cd417de3d1d015fc3bfd2b1ea46dfc7bab72ef86f1cc7cc9c78e728b34a6d1fd |
| [futures-util-0.3.34](https://crates.io/crates/futures-util/0.3.34) | MIT OR Apache-2.0 | 0d50a92467f8ba5dd6e3ee5d4bd04d73ab2e4e1c44474a0674821dfce14b79bc |
| [http-1.6.0](https://crates.io/crates/http/1.6.0) | MIT OR Apache-2.0 | a07dc2d082802d1782faa5b3c8ac252f3a4fc89f51e76c3f37dc2d1a5b857c05 |
| [http-body-1.1.0](https://crates.io/crates/http-body/1.1.0) | MIT | ca2a8f2913ee65f60facd6a5905613afaa448497a0230cc41ce022d93290bc2c |
| [http-body-util-0.1.5](https://crates.io/crates/http-body-util/0.1.5) | MIT | 23169fe34a5fbcdd3f3862e78fb9b6fccd5f02a6dc6f732547005d45631ce71c |
| [httparse-1.10.1](https://crates.io/crates/httparse/1.10.1) | MIT OR Apache-2.0 | 6dbf3de79e51f3d586ab4cb9d5c3e2c14aa28ed23d180cf89b4df0454a69cc87 |
| [httpdate-1.0.4](https://crates.io/crates/httpdate/1.0.4) | MIT OR Apache-2.0 | 62d75c6c4b2ce8385bdbe2bd2355b3df6a50f75d42b18d460d05c6e094c025b3 |
| [hyper-1.13.1](https://crates.io/crates/hyper/1.13.1) | MIT | 0b4103e2402359816f712c8d94e2258d6a1af36030e67bdec27448b22526eb0c |
| [hyper-util-0.1.22](https://crates.io/crates/hyper-util/0.1.22) | MIT | 94af64f0498600fb68aac31ebe9a148489f3f12b989fc22072be2b82368e268a |
| [matchit-0.8.4](https://crates.io/crates/matchit/0.8.4) | MIT AND BSD-3-Clause | 47e1ffaa40ddd1f3ed91f717a33c8c0ee23fff369e3aa8772b9605cc1d22f4c3 |
| [mime-0.3.18](https://crates.io/crates/mime/0.3.18) | MIT OR Apache-2.0 | d5848f5a9e8117cf94f2f90faac24a87ff81600ff8628c1e3deaab572e76bfa1 |
| [mio-1.2.6](https://crates.io/crates/mio/1.2.6) | MIT | 2cdc282e00476816b4c0672d24e3cbf09caf9fef4916d8910fd9ffcefaebdc0b |
| [percent-encoding-2.3.2](https://crates.io/crates/percent-encoding/2.3.2) | MIT OR Apache-2.0 | 9b4f627cb1b25917193a259e49bdad08f671f8d9708acfd5fe0a8c1455d87220 |
| [pin-project-lite-0.2.19](https://crates.io/crates/pin-project-lite/0.2.19) | Apache-2.0 OR MIT | f120c8d5021b34abd2f2ffd7ee96687cbcd6c54a3e68d86b6169f4a5cd480ffe |
| [serde_path_to_error-0.1.20](https://crates.io/crates/serde_path_to_error/0.1.20) | MIT OR Apache-2.0 | 10a9ff822e371bb5403e391ecd83e182e0e77ba7f6fe0160b795797109d1b457 |
| [slab-0.4.12](https://crates.io/crates/slab/0.4.12) | MIT | 0c790de23124f9ab44544d7ac05d60440adc586479ce501c1d6d7da3cd8c9cf5 |
| [socket2-0.6.7](https://crates.io/crates/socket2/0.6.7) | MIT OR Apache-2.0 | 6c82ecb6d3ec0fdcb95f7888314ae961077031c05fb6977ed0f27dab5433f17b |
| [sync_wrapper-1.0.3](https://crates.io/crates/sync_wrapper/1.0.3) | Apache-2.0 | 38e2e59f9899319b8392d162b49e5c1aa92bea310f46378de43eba6e47f5aebb |
| [tokio-1.54.2](https://crates.io/crates/tokio/1.54.2) | MIT | f7702d3d4e86c25d85d951165f46c3ca888d603a63ed730268bec62f60d67312 |
| [tokio-macros-2.7.2](https://crates.io/crates/tokio-macros/2.7.2) | MIT | 78773a2a397f451582ce068015985c33193cf6dea8b74d2a639fe457b2f07b0e |
| [tower-0.5.3](https://crates.io/crates/tower/0.5.3) | MIT | ebe5ef63511595f1344e2d5cfa636d973292adc0eec1f0ad45fae9f0851ab1d4 |
| [tower-layer-0.3.3](https://crates.io/crates/tower-layer/0.3.3) | MIT | 121c2a6cda46980bb0fcd1647ffaf6cd3fc79a013de288782836f6df9c48780e |
| [tower-service-0.3.3](https://crates.io/crates/tower-service/0.3.3) | MIT | 8df9b6e13f2d32c91b9bd719c00d1958837bc7dec474d94952798cc8e69eeec3 |
| [windows-sys-0.61.2](https://crates.io/crates/windows-sys/0.61.2) | MIT OR Apache-2.0 | ae137229bcbd6cdf0f7b80a31df61766145077ddf49416a728b02cb3921ff3fc |
