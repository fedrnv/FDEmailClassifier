# FDEC-025 verifier dependency delta license review

This bounded review covers the 18 exact registry packages newly added to the
root lockfile by the synthetic verifier candidate. The Python lockfile adds a
subset of 17 of these packages; it adds no other registry package. It does not
review the rest of either dependency graph, approve any model or dataset, or
authorize distribution. FDEC-047 and all release gates remain open.

Each package archive was obtained from the existing local Cargo registry cache
and its SHA-256 verified against the candidate lockfile. Package name, version,
source, license expression and the unmodified root license/notice files below
were read from that exact archive. Paths are relative to
`docs/api/dependency-notices/<package-version>/`. The candidate does not modify
these upstream packages. Hashes identify the archived bytes, not a compiled
artifact; lockfiles and registry origin remain part of the reviewed identity.

| Exact package | Manifest expression | Selected terms | Archive SHA-256 | Preserved license/notice files and SHA-256 |
| --- | --- | --- | --- | --- |
| `base64ct-1.8.3` | `Apache-2.0 OR MIT` | Apache-2.0 | `2af50177e190e07a26ab74f8b1efbfe2ef87da2116221318cb1c2e82baf7de06` | `LICENSE-APACHE` (`a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5`), `LICENSE-MIT` (`2d1c57bff28344b9e698f51063bc8509799cc4c99a4e0cf2aa3f7e7c3e1f9a9d`) |
| `const-oid-0.9.6` | `Apache-2.0 OR MIT` | Apache-2.0 | `c2459377285ad874054d797f3ccebf984978aa39129f6eafde5cdc8315b612f8` | `LICENSE-APACHE` (`a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5`), `LICENSE-MIT` (`bada9e7ed8dc00d63502053c455d7c8d7575dfb7e8277a2a832531844d900682`) |
| `curve25519-dalek-4.1.3` | `BSD-3-Clause` | BSD-3-Clause; see FDEC-258 | `97fb8b7c4503de7d6ae7b42ab72a5a59857b4c937ec27a3d4539dba95b5ab2be` | `LICENSE` (`cca0bd3c4fcdba74145ef9d49c62337e2c9fbf9368288f11d0547f1b0273219f`) |
| `curve25519-dalek-derive-0.1.1` | `MIT/Apache-2.0` | Apache-2.0 | `f46882e17999c6cc590af592290432be3bce0428cb0d5f8b6715e4dc7b383eb3` | `LICENSE-APACHE` (`a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2`), `LICENSE-MIT` (`23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3`) |
| `der-0.7.10` | `Apache-2.0 OR MIT` | Apache-2.0 | `e7c1832837b905bbfb5101e07cc24c8deddf52f93225eee6ead5f4d63d53ddcb` | `LICENSE-APACHE` (`a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5`), `LICENSE-MIT` (`ad64fcb9589f162720f3cc5010ad76ca6ad3764e11861f9192c489df176bb71d`) |
| `ed25519-2.2.3` | `Apache-2.0 OR MIT` | Apache-2.0 | `115531babc129696a58c64a4fef0a8bf9e9698629fb97e9e40767d235cfbcd53` | `LICENSE-APACHE` (`78779d420019e6b4630376af8e86b6b335ee8a2f89ede6e0411e0469a326aaa4`), `LICENSE-MIT` (`b3470648aff02beb36d7a53240fc9260ed80ed93bd43bace6b67d7ef7336ee33`) |
| `ed25519-dalek-2.2.0` | `BSD-3-Clause` | BSD-3-Clause; see FDEC-258 | `70e796c081cee67dc755e1a36a0a172b897fab85fc3f6bc48307991f64e4eca9` | `LICENSE` (`7a313964a6e050794d2ad57f4863c11f6bbe055c0ae6ce2cf3b9fc45150bada3`) |
| `fiat-crypto-0.2.9` | `MIT OR Apache-2.0 OR BSD-1-Clause` | Apache-2.0 | `28dea519a9695b9977216879a3ebfddf92f1c08c05d984f8996aecd6ecdc811d` | `LICENSE-APACHE` (`9eacbcb81be660840c714a560a9d65ba07913db98dd4baf969f78dd499fdd60f`), `LICENSE-BSD-1` (`0c1240e29b4a2c528bcc3ccc38a98b1dba5e3e6b465da910208935f082e2ced6`), `LICENSE-MIT` (`0034712d5e97a4f5b900a160a5c19d582b740d8e0638b4e44fd07e7b492dcd13`) |
| `getrandom-0.2.17` | `MIT OR Apache-2.0` | Apache-2.0 | `ff2abc00be7fca6ebc474524697ae276ad847ad0a6b3faa4bcb027e9a4614ad0` | `LICENSE-APACHE` (`aaff376532ea30a0cd5330b9502ad4a4c8bf769c539c87ffe78819d188a18ebf`), `LICENSE-MIT` (`42fa16951ce7f24b5a467a40e5b449a1d41e662f97ca779864f053f39e097737`) |
| `pkcs8-0.10.2` | `Apache-2.0 OR MIT` | Apache-2.0 | `f950b2377845cebe5cf8b5165cb3cc1a5e0fa5cfa3e1f7f55707d8fd82e0a7b7` | `LICENSE-APACHE` (`a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5`), `LICENSE-MIT` (`ad64fcb9589f162720f3cc5010ad76ca6ad3764e11861f9192c489df176bb71d`) |
| `rand_core-0.6.4` | `MIT OR Apache-2.0` | Apache-2.0 | `ec0be4795e2f6a28069bec0b5ff3e2ac9bafc99e6a9a7dc3547996c5c816922c` | `LICENSE-APACHE` (`6df43f6f4b5d4587f3d8d71e45532c688fd168afa5fe89d571cb32fa09c4ef51`), `LICENSE-MIT` (`209fbbe0ad52d9235e37badf9cadfe4dbdc87203179c0899e738b39ade42177b`) |
| `rustc_version-0.4.1` | `MIT OR Apache-2.0` | Apache-2.0 | `cfcb3a22ef46e85b45de6ee7e79d063319ebb6594faafcf1c225ea92ab6e9b92` | `LICENSE-APACHE` (`a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2`), `LICENSE-MIT` (`c9a75f18b9ab2927829a208fc6aa2cf4e63b8420887ba29cdb265d6619ae82d5`) |
| `semver-1.0.28` | `MIT OR Apache-2.0` | Apache-2.0 | `8a7852d02fc848982e0c167ef163aaff9cd91dc640ba85e263cb1ce46fae51cd` | `LICENSE-APACHE` (`62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a`), `LICENSE-MIT` (`23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3`) |
| `signature-2.2.0` | `Apache-2.0 OR MIT` | Apache-2.0 | `77549399552de45a898a580c1b41d445bf730df867cc44e6c0233bbc4b8329de` | `LICENSE-APACHE` (`a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5`), `LICENSE-MIT` (`b3470648aff02beb36d7a53240fc9260ed80ed93bd43bace6b67d7ef7336ee33`) |
| `spki-0.7.3` | `Apache-2.0 OR MIT` | Apache-2.0 | `d91ed6c858b01f942cd56b37a94b3e0a1798290327d1236e4d9cf4eaca44d29d` | `LICENSE-APACHE` (`a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5`), `LICENSE-MIT` (`c995204cc6bad2ed67dd41f7d89bb9f1a9d48e0edd745732b30640d7912089a4`) |
| `syn-2.0.119` | `MIT OR Apache-2.0` | Apache-2.0 | `872831b642d1a07999a962a351ed35b955ea2cfc8f3862091e2a240a84f17297` | `LICENSE-APACHE` (`62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a`), `LICENSE-MIT` (`23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3`) |
| `wasi-0.11.1+wasi-snapshot-preview1` | `Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT` | Apache-2.0 | `ccf3ec651a847eb01de73ccad15eb7d99f80485de043efb2f370cd654f4ea44b` | `LICENSE-APACHE` (`a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2`), `LICENSE-Apache-2.0_WITH_LLVM-exception` (`268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5`), `LICENSE-MIT` (`23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3`) |
| `zeroize-1.9.2` | `Apache-2.0 OR MIT` | Apache-2.0 | `85ccff8a4805aba1eaa4cd4afcd49f7557dd2cf5fd79ffc37f8959466effc5aa` | `LICENSE-APACHE` (`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`), `LICENSE-MIT` (`8c7516d4b27b1e495be5e38b612298b63de48d05f49cdac94f70f3cd70f8864b`) |

For the dual- or multi-licensed packages above, this review selects the
Apache-2.0 alternative. The two dalek packages require BSD-3-Clause and are
covered by [the exact-package FDEC-258 review](dependency-audit-bsd-v1.md).
The candidate's use of the reviewed packages is compatible with the project's
Apache-2.0 code subject to the selected terms. Source and binary distributors
must satisfy applicable Apache and BSD conditions, preserve relevant copyright,
license, disclaimer and NOTICE text, and provide appropriate attribution; no
upstream name may be used for endorsement where the BSD terms prohibit it.
Retaining all supplied root license alternatives here does not select all of
those alternatives or remove the need to inspect actual distribution materials.

The `cargo deny` license result is a configured expression check, not an
exhaustive source-code or security review. This review identifies archived
root notices and does not establish that all other packages, embedded materials,
training data or model artifacts are cleared. Repeat the review on any package
version, archive or source change; a future release must verify its actual graph
and ship its required notices before any separate distribution authorization.
