# FDEC-328 verification

Source ad0c477fda9ca6a7f83265130771fffad35b1a01, tree d43a6db245a3384dcbf9d5087844d7e22eb7164d. Published exclusive claim
a7f645a346bc692b5cd86c514765a9a569ccff8c. Policy SHA-256
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a and
repository rules SHA-256
d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
Readiness binds all applicable source hashes. Manual model gpt-6.2-sol,
enabled Windows Administrator, Python 3.13.17, pinned stable Rust and Cargo
1.98.0 on x86_64-pc-windows-msvc.

## Focused acceptance

| Criterion | Local command or check | Outcome |
| --- | --- | --- |
| AC-01 | `python docs/api/test-license-exceptions.py` | PASS, nine fixtures. The exact matchit expression passes for 0.8.4. The same expression rejects a different release or package. Existing BSD and LLVM checks passed. |
| AC-01 | `cargo deny --locked --manifest-path Cargo.toml --config deny.toml check licenses` in root and the disposable REST probe. `cargo deny --locked --manifest-path bindings/python/Cargo.toml --config deny.toml check licenses` in root. | Each exit 0. The expected unused matchit exception appears in root and Python. The Python-only target-lexicon exception is unused in root and REST. |
| AC-01, AC-02 | Compare archived official sparse-index checksums, published package manifests, local Cargo registry archives, locked registry entries, and upstream notices. | PASS. The two live locks change exactly the four Serde records. Every candidate pin matches the verified actual archive. The two exact matchit notice files match archive bytes and the Serde notices match preserved bytes from prior versions. |
| AC-02 | `cargo test --locked -p fdemailclassifier-core --lib schema::tests` | PASS, four schema tests. |
| AC-02 | `cargo check --locked -p fdemailclassifier-example` | PASS, public Rust SDK consumer example. |
| AC-02 | `cargo test --locked -p fdemailclassifier-ffi --features synthetic-fixtures --lib boundary::tests` | PASS, six synthetic stable ABI tests, including result JSON copy. |
| AC-02 | `cargo check --locked --manifest-path bindings/python/Cargo.toml` | PASS. A local default extension build with `cargo build --locked --manifest-path bindings/python/Cargo.toml` passed. `python -m unittest discover -s bindings/python/tests -p test_binding.py -v` passed eight tests with three synthetic-feature-only cases skipped. |
| AC-02 | `cargo tree --locked -e features -i serde_json` and `cargo test --locked -p fdemailclassifier-server` in the disposable REST probe. | PASS. Axum enables RawValue on the fixed serde_json. Three synthetic loopback HTTP tests passed, including validation, runtime recovery and OpenAPI/schema parity. |
| AC-01, AC-02 | `git -c core.autocrlf=false diff --cached --check` and exact staged paths review. | PASS. The historical FDEC-258 audit, frozen task inputs, FDEC-036 source, SDK and C ABI, and advisory configuration retain their accepted bytes. |

Cargo-deny 0.22.3 was obtained from its official Windows release with
publisher archive SHA-256
244ce1116e926a0c16dec32fffcaac92f6580c14768c8609c3be6861291d724c
and executable SHA-256
634edbb3b40146edad493c73167f40d39f83635488282b2ee16ce122119b2552.
The RustSec database resolved to
65a1036c9f9dd0462391d097dc7c0933d33e7e65. The root lock SHA-256 is
87550b6812541c2ee9a25e557ac05e0249ac326e8ce37e74f72d4d72f0df9d7e,
and the Python lock SHA-256 is
18eec4b9f9c99af735ead6287fb5eb5b27934f236e2630442c36b7312e5eaf0b.
The scratch REST lock SHA-256 is
a8f67ec93f1649c7218d98f6f6824e66ffe75c26f01a8078f471fe2265ee7a1d.

## Advisory results

`cargo deny --locked --manifest-path Cargo.toml --config deny.toml check advisories`
in root and in the REST probe each returned exit 1 for
[RUSTSEC-2026-0620](https://rustsec.org/advisories/RUSTSEC-2026-0620.html).
The three serde_json findings and the yanked Serde family cleared in all
graphs. The existing curve25519-dalek 4.1.3 advisory requires a nightly
compiler and AVX-512 IFMA/VL for its affected path. The exact crate's
`build.rs` and `src/backend/vector/mod.rs` matched the local compiled
sources byte for byte. Build-script output for the root and REST builds
selected `simd` with 64-bit words and emitted no `nightly` cfg. No rustup
overrides, Rust flags or AVX-512 target features applied. SDK packaging
pins stable 1.98.0 on x86_64 Linux. The documented native Python feature
choices keep the upstream Rust toolchain pin and configure the inference
backend. They do not change the Dalek compiler channel. This result bounds
the finding to the verified configuration and the exact crate's documented
stable-compiler prerequisite. It does not qualify alternate builds.

`cargo deny --locked --manifest-path bindings/python/Cargo.toml --config deny.toml check advisories`
also returned exit 1. In addition to Dalek, it reports PyO3 0.23.5
[RUSTSEC-2025-0020](https://rustsec.org/advisories/RUSTSEC-2025-0020.html)
and [RUSTSEC-2026-0177](https://rustsec.org/advisories/RUSTSEC-2026-0177.html).
The Python lock retains the exact prior PyO3 record. The binding converts
existing strings with downcast and to_str and registers functions with
wrap_pyfunction, with no affected from_object or new_closure call sites in
binding source. The root and REST graphs have no PyO3 edge. Keep these
residual Python findings visible for FDEC-047 and release qualification.

## Probe and ownership

The scratch REST workspace applied the retained patch with SHA-256
b0076b2c9a7359989c506121a31ca719fc0f57825dfd3d83e5dde5e61af232d3
and refreshed its service manifest and lock to the corrected Serde pins.
The first probe omitted the compile-time SDK README. Copying that exact
tracked input restored the intended fixture and the three tests passed.
Git apply materialized two matchit notices with CRLF in the probe. Their
normalized contents matched the archives. The probe then used the exact
archive bytes from the correction. The published file bytes match the
registry archive directly. The patch and retained implementation were
preserved, and only synthetic mail and loopback were used.


## Cleanup blocker and handoff

The automatic command approval policy rejected the native PowerShell cleanup
invocation before execution and reported `blocked by policy`. The invocation
specified literal, verified paths in the two owned directories and used
`Remove-Item -LiteralPath ... -Recurse -Force` for directories. No cleanup
was retried and no file was removed by the rejected command.

At the post-rejection inspection, the existing owned scratch was
`C:/GitHub/fdec328-tools`, including `root-target`, `probe-target`,
`rest-probe`, `python-smoke`, the Cargo-deny extraction, verified crate
archives, temporary scripts and audit logs. The other owned workspace was
`C:/GitHub/fdec328-isolated`, including its ignored
`target/fdec258-license-fixtures` and `target/.rustc_info.json`. These
outputs are independent of the published configuration and lockfiles. The
retained FDEC-036 workspace and patch are outside the cleanup boundary.

FDEC-328 is technically verified and published. Required disposal is still
pending. An authorized host owner can clear and attest the owned scratch, or
an explicit command policy authorization can permit cleanup of the exact
paths. Then refresh published main and revalidate the claim, rule and input
hashes, and close only after recording verified cleanup. There is no
FDEC-328 first-closure request yet.

The blocked cleanup does not change the already published dependency
inputs. FDEC-036 may independently revalidate the published graph and
resume under its own accepted owner, scope and readiness. It needs to
refresh the service manifest and lock, use the published matchit notices
and repeat directly affected verification on its actual candidate. This
handoff does not authorize distribution, release, real data or model use.
FDEC-047 and the final objective review retain their accepted scope.
