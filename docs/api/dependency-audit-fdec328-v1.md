# FDEC-328 REST dependency admission

The prospective Axum REST graph resolves [matchit 0.8.4](https://crates.io/crates/matchit/0.8.4)
from crates.io. The root and isolated Python locks carry the Serde refresh.
The REST graph is a disposable local probe of the retained FDEC-036 candidate.

| Exact crate | Manifest terms | Registry archive SHA-256 |
| --- | --- | --- |
| matchit 0.8.4 | MIT AND BSD-3-Clause | `47e1ffaa40ddd1f3ed91f717a33c8c0ee23fff369e3aa8772b9605cc1d22f4c3` |
| serde 1.0.230 | MIT OR Apache-2.0 | `8437a8b4601ee770ce0c773480d21c760ee62f8fd64acfa662c4ab70a984f7a9` |
| serde_core 1.0.230 | MIT OR Apache-2.0 | `10d1b8f4d9b0d838d1d99669695e4f1624eee663c864b8082bf19e9ee97d9d28` |
| serde_derive 1.0.230 | MIT OR Apache-2.0 | `b0ae7ca74a3d1f19b1f0505dd53c9be96d8f4b54175516764124da7422cfb85e` |
| serde_json 1.0.157 | MIT OR Apache-2.0 | `debc07d7854b58dfc9e9b75c1ed833dbc8fa7e5a1458fc0c7e33d217567eb9cc` |

The matchit archive includes its [MIT license](dependency-notices/matchit-0.8.4/LICENSE)
(SHA-256 `de701d0618d694feb1af90f02181a1763d9b0bdeb70a3a592781e529077dba65`)
and the bundled [HttpRouter BSD-3-Clause license](dependency-notices/matchit-0.8.4/LICENSE.httprouter)
(SHA-256 `162ce11ad71338d0a0c6ebaf5c48af72c6ae237b468859d3656fe2d9ed3f3a85`).
The exact exception in `deny.toml` admits matchit 0.8.4 under the repository
policy. Both upstream terms apply. A source distribution that contains the crate must
retain both notices. A binary distribution that incorporates it must
reproduce the applicable notices and terms in its accompanying materials.
The BSD non-endorsement condition applies.

For all four Serde packages, the bundled license bytes match the prior
versions' notices under `dependency-notices/`. The Apache text has SHA-256
`62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a`
and the MIT text has SHA-256
`23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3`.
This review selects Apache-2.0 and retains both upstream terms. Serde's
1.0.230 family replaces the yanked 1.0.229 family. The 1.0.157 JSON pin
meets the minimum patched version for all three findings.
[RUSTSEC-2026-0649](https://rustsec.org/advisories/RUSTSEC-2026-0649.html),
[RUSTSEC-2026-0650](https://rustsec.org/advisories/RUSTSEC-2026-0650.html),
[RUSTSEC-2026-0659](https://rustsec.org/advisories/RUSTSEC-2026-0659.html).

### Existing curve25519-dalek finding

The version-based advisory scan still reports curve25519-dalek 4.1.3.
For this exact version, the affected AVX-512 backend requires a nightly
compiler and runtime CPU support for AVX-512 IFMA and VL. The verified crate
archive's build script emits the `nightly` cfg only on the nightly channel,
and its vector backend gates the IFMA module on that cfg. This path is
unreachable for the repository's pinned stable 1.98.0 builds without forced
compiler cfgs. The documented SDK source package pins stable 1.98.0, and the
Python CPU options select native inference features while keeping the same
Rust pin. The local evidence covers the default Windows x86_64 build. Any
nightly build, forced cfg, changed crate version or altered toolchain
configuration requires a fresh decision. The advisory remains active.
[Official RustSec advisory](https://rustsec.org/advisories/RUSTSEC-2026-0620.html).

FDEC-047 owns the full distribution review. External release and any model or
dataset redistribution require separate approval and an audit of the actual
materials.
