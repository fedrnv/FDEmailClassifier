# FDEC-269 verification

Published implementation base: `5c96071`. FDTasks developer policy 5.7
SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`;
native task admission remains qualified as 5.6. Tests used Windows and the
owner-authorized Linux VPS, with fixed synthetic inputs and public test
signatures. No hosted acceptance tests, CUDA, trained weights, real mail,
deployment or publication were used.

## Outcome and boundaries

Python host startup accepts an optional `model_roles` tuple naming any nonempty
subset of `provider_833`, `provider_1234` and `base_encoder`. Omission and
`None` select the existing full profile. Only an exact tuple of distinct plain
strings is accepted; empty, oversized, duplicate, unknown and subclass or
non-string inputs are rejected without invoking user conversions. Startup
rejects malformed profiles before consuming the protected bundle.

`PendingBoundResult.bind` and every `BoundResult.classification_json` read
independently accept the expected role tuple and check it against the immutable
core result and a freshly checked observation. A partial result fails if the
caller omits its expected profile. An invalid profile is rejected before the
pending result is consumed; a syntactically valid wrong profile, wrong input
or invalid observation fails and consumes it, preserving the existing one-shot
boundary. The high-level `Classifier.from_host_bundle` forwards the option,
and the typed stub and README describe it. Host-supplied profile and signed
inputs are not a trust anchor, model admission or a publication fence.

The Python API does not change model hashes or admit Q8/Q4 candidates, does not
reduce the existing three protected snapshots, and does not establish accuracy
or real-mail authority. The synthetic profile factory is feature-gated and
absent from normal builds. Integration and the remaining non-pruning model
optimizations are separate work.

## Local checks

| AC | Check | Result |
| --- | --- | --- |
| AC-01, AC-02 | Windows CPython 3.13: offline synthetic wheel and `python -B -m unittest -v test_bound_result test_host_runtime` | PASS: 11, two skipped (POSIX-only fork and the separately run native fixture). Seven subprocesses exercised every profile, exact expected roles at both boundaries, wrong or omitted profile, stale status, wrong input, malformed roles and one-shot behavior. |
| AC-01 | Windows CPU wheel with `native-cpu,synthetic-fixtures` and the public random GGUF fixture: `python -B -m unittest -v test_host_runtime.HostCpuFixtureTests` | PASS: one test, including real host startup and release for all seven subsets and high-level startup with one role. The 15,676,512-byte random GGUF SHA-256 is `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`; it is not a trained classifier. |
| AC-02 | Windows CPU/synthetic wheel: `python -B -m unittest -v test_bound_result` | PASS: six, one POSIX-only skip. |
| AC-03 | Windows normal offline wheel, explicit absence assertion for `_synthetic_bound_classifier`, and the same two-module unittest command | PASS: five, eight feature/native skips. Existing default/full and malformed startup paths remain covered. |
| AC-02, AC-03 | Linux VPS, isolated CPU synthetic build and `python -B -m unittest -v test_bound_result test_host_runtime` | PASS: 12, one native-fixture skip. All seven profiles and existing full-profile fork guards ran. A subsequent targeted test passed both active/completed fork cases for full and partial profiles. Python warned that forking a multithreaded process can deadlock; these bounded checks do not qualify general fork use. |
| Static | `cargo clippy --offline --locked --manifest-path bindings/python/Cargo.toml --all-targets --features synthetic-fixtures -- -D warnings`; strict mypy on `bindings/python/python/fdemailclassifier`; both workspace `cargo fmt --all -- --check`; `git diff --check` | PASS. |

The synthetic and normal wheels were built offline with the pinned maturin and
`--locked`. The native wheel used the pinned llama.cpp revision
`29b52d398b294509746ec0a3f28948a3107c0213`, with CUDA and Vulkan disabled.
Windows wheel SHA-256 values are `ee30e4baef861ffb7d0ccbb710b6be4de2330b856055bac5bbea49b2b339b183`
(synthetic), `c27f51e280340176b16d15fd0502129c45116e1a8d285c5b11299b9da2b2c5db`
(native/synthetic) and `a9599adab350a2111954896f85133850a363ac1c17378f2c968bd22812f2c340`
(normal). Wheels remain local and are not release artifacts.

The first synthetic compile rejected an insufficiently general closure lifetime;
the corrected closure compiled. The first Linux transfer stopped before build
because a Windows archive used CRLF while its patch used LF. A new overlay with
individually verified source hashes corrected the transfer; the changed isolated
candidate passed. The Linux suite and follow-up ran in separate private-network,
bounded, swap-free units `fdec269-linux-synthetic-v2-20261205` and
`fdec269-linux-fork-v3-20261205`. Linux's first full-suite test file SHA-256 was
`5a980eddc5c34b86887b21c17860fe09fb020a5950f2e8edf89186552c709ff8`;
the final fork-extension test SHA-256 is below. Other changed code matched
the following normalized Windows source hashes before the Linux build.

Three task-owned extracted wheel directories (about 20 MiB) were verified
byte-identical to retained wheels, but automatic policy review rejected their
deletion with `blocked by policy`; they remain untouched. No previously denied
cleanup target was retried.

## Normalized source SHA-256

- `bindings/python/README.md`: `a607e14c81bd406f5f2a4b9e2ec9d73569185bd0e5b9fa0d59c2a8c272f1204a`
- `bindings/python/src/lib.rs`: `cc4a5ff5df2ee99335a329797cf4076b8b72227e83346088e6a679b446b219cf`
- `bindings/python/src/profile.rs`: `f770ffabb4bb44a0865541d4e146527e95f5c166fe3da8c5d4b87e330b156c8c`
- `bindings/python/src/bound.rs`: `80d709325dfefe15adbdad115cdb8c4f5259037c4768a387530fd14b1016ba1a`
- `bindings/python/src/candidate.rs`: `05b3748ffa3162f6d3bfab4e893ecb018b4952398965efaf01e4125e39eb4ba0`
- `bindings/python/python/fdemailclassifier/__init__.py`: `f9ce121a4499f6d039333d761c428a3a52c40c6a999af0e8e9bc7bf9fec319ab`
- `bindings/python/python/fdemailclassifier/_native.pyi`: `3bf3ddab27223d17180b54e92417cc22550c6ecee14cb8abfbb87df392fd76bf`
- `bindings/python/tests/test_bound_result.py`: `4d16b4ed1f53c7c4b01ed62134e76b10f10146cbaa3b5765436250cc1bca294c`
- `bindings/python/tests/test_host_runtime.py`: `8fc818af5f509ed105c174dc1b1cd09681d2b3e5011c924afded164cfcb97205`
- `crates/core/src/runtime/selected/synthetic.rs`: `3298d179ca3c04c3b561c3c7e2884ae5e3f20fa2ef3bd08f75e7ebfe95192049`
