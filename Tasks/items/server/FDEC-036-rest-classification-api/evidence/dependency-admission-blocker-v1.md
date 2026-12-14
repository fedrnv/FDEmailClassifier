# FDEC-036 local REST candidate and dependency admission blocker

Claim and source baseline
68ca0a683cc2036d38e775c2a298e9091bee72f3 on authoritative main.
D006 activation e9ef0d4e75bbe60010fc9b13b7364298d4db7272.
FDEC-036 TASK.md SHA-256
3b0a9cc2e2852d5974da998aa5e402a85887c46c54c84c3dfce1ac7c9c02e1ac.
FDTasks 5.13 policy SHA-256
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.
Repository rules SHA-256
d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8a.
Manual selected model gpt-6.2-sol. Windows x86_64, enabled Administrator and
stable Rust 1.98.0. The claim readiness record binds applicable rule sources.

## Local verification

The unpublished candidate implements Axum 0.8.9 with HTTP/1, JSON and Tokio.
The standalone binary starts only with explicit numeric loopback binding and
has a metadata-only classifier state. The embedded host path requires an
independently admitted SDK and a callback that checks model and prepared input
authority before submission and again immediately before returning a result.
No real model, credential, email or non-loopback listener was used.

- `cargo test --locked -p fdemailclassifier-server` passed three actual loopback
  HTTP tests with fixed synthetic mail. The tests cover health, version, strict
  input and content validation, declared and streamed body caps, batch cap,
  validation before dispatch, error codes, unavailable classification and
  recovery, post-inference authority revocation and no partial batch results,
  and concordance of the served OpenAPI and classification result schema.
  Initial test attempts found a Settings builder mismatch and the synthetic
  worker's single-session resource limit. The final fixture reuses one worker.
- `rustfmt --check --edition 2024 crates/server/src/lib.rs crates/server/src/main.rs`
  and `cargo clippy --locked -p fdemailclassifier-server --all-targets --no-deps -- -D warnings`
  passed. The earlier Clippy run over the core dependency flagged its existing
  infallible destructuring match at crates/core/src/runtime/selected.rs:1051.
- The authored-source diff whitespace check passed. The unchanged bytes of
  two official MIT notice texts include trailing blank lines, so authored
  source whitespace checks exclude dependency notice files. The 29 added
  dependency archives each passed SHA-256 comparison with the candidate lock.
  Exact bundled license notices, SPDX terms and the SHA-256 inventory are in
  the retained local candidate. Existing external lock records were unchanged.
- Cargo-deny 0.22.3 was obtained from its official Windows release with the
  publisher's SHA-256
  244ce1116e926a0c16dec32fffcaac92f6580c14768c8609c3be6861291d724c.

## Admission results and restart

`cargo deny --locked check licenses advisories` failed the actual candidate.
Axum 0.8.9 resolves matchit 0.8.4 with MIT AND BSD-3-Clause. Both upstream
notice files were preserved. The repository config requires an explicit
exception for that exact version, following the FDEC-258 precedent. The
approved FDEC-036 paths allow the service manifest and lock, and the proposed
deny.toml exception requires separate owner authority.

The direct application uses typed object deserialization with string fields
and enums. It has no RawValue, untyped request Value or boolean map keys.
The locked feature tree nonetheless confirms Axum's JSON dependency enables
serde_json/raw_value. The existing serde_json 1.0.151 has RustSec 0649, 0650
and 0659 findings, and the serde 1.0.229 family is yanked. The current lock
therefore fails admission for the new HTTP input boundary.

A disposable scratch probe updated serde, serde_core and serde_derive to
1.0.230 and serde_json to 1.0.157 in the workspace and isolated Python locks,
and used only an exact matchit@0.8.4 BSD-3-Clause exception. Both Cargo-deny
license checks passed, and the three REST HTTP tests passed on those versions.
The Python binding passed cargo check with its separate lock. A standalone
binary smoke test passed help and version, rejected a non-loopback listen
argument, and verified loopback health and a 503 classification response.
The test process was stopped through its owning child process handle.
The remaining workspace advisory was RUSTSEC-2026-0620 for existing
curve25519-dalek 4.1.3. Upstream identifies stable Rust as a workaround for
this exact version. The probe used repository-pinned stable Rust 1.98.0 with
the default x86_64-pc-windows-msvc target, no RUSTFLAGS or
CARGO_ENCODED_RUSTFLAGS, and no AVX-512 target features in rustc --print cfg.
The advisory scan remained a failure and used the unchanged advisory policy.
[Official advisory](https://rustsec.org/advisories/RUSTSEC-2026-0620.html)

Resume after an authorized and published dependency correction admits
matchit@0.8.4 with its exact notices, updates the shared serde and serde_json
pins, and records the applicable decision for the existing dalek advisory.
The probe changed crates/core/Cargo.toml, crates/ffi/Cargo.toml,
bindings/python/Cargo.toml and bindings/python/Cargo.lock beyond FDEC-036's
allowed paths, in addition to deny.toml. The service manifest and root lock
will need refresh against the resulting baseline. Revalidate exact scope,
ownership and affected interfaces before publishing the candidate or
appending a verified closure and first version request.

The owned Cargo outputs, scratch probe and verification-tool extraction were
removed. Existing shared caches and unrelated workspaces were preserved.
The service changes remain local in C:/GitHub/fdec036-isolated. The retained
patch C:/GitHub/fdec036-tools/rest-candidate.patch has SHA-256
b0076b2c9a7359989c506121a31ca719fc0f57825dfd3d83e5dde5e61af232d3.
The reverse-apply check confirmed it represents the retained candidate. This
checkpoint binds the local findings and records the Blocked state. FDEC-036
has no verified closure or first version request.