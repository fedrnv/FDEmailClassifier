# FDEC-032 installed Python SDK acceptance

Verified from published source `549533121ce1b26cb6494c1a7ec8240f4090c47d`,
tree `8ad37d7f3562ad7bf08b572eca42f6f14dbfe5a1`, with FDTasks 5.13 policy
SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`
and repository rules SHA-256
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
D004's verified closure clears the checkpoint's prerequisite. D011's
verified closure clears the priority handoff. The published codex owner
resumed FDEC-032 using the manual 5.13 adoption and an LF detached worktree.

## Current Windows acceptance

Windows x86-64, CPython 3.13.17, Rust 1.98.0 (`88d9e12ae178fab0fb5cc050a94da85685d449ea`),
maturin 1.10.2 from the existing local tool environment, and OpenSSL 3.2.1
for public synthetic signature fixtures. The Python subworkspace lock SHA-256
is `a7da90531ddf2ed2c754d88ee8cd6be93fd369a2fb0db42dc45d712b8c263085`.

- Built using `maturin build --offline --locked --manifest-path bindings/python/Cargo.toml
  --interpreter <CPython-3.13> --out <mode-wheel-directory>` with a new
  task-owned `CARGO_TARGET_DIR`, once with default features and once adding
  `--features synthetic-fixtures`. Both produced a `cp313-cp313-win_amd64` wheel.
- Created separate fresh environments with `python -m venv <mode-venv>`.
  In each ran `python -I -B -m pip --disable-pip-version-check install
  --no-index --no-deps <wheel>` and used its interpreter for all checks.
  Both loaded the package and extension from the installed environment.
  Direct wheel inspection found one `.pyd`, the `py.typed` marker and a
  parseable `_native.pyi`, with no GGUF or SafeTensors payload. The ordinary
  wheel exposed no synthetic fixture factory.
- Ran `python -I -B -m unittest discover -s bindings/python/tests -v`
  in each environment, with `FDEC_EXPECT_SYNTHETIC=1` only in the synthetic
  environment. The ordinary wheel reported 54 run, 31 passed and 23 skipped.
  The synthetic wheel reported 54 run, 41 passed and 13 skipped. Skipped cases require Linux,
  a technical GGUF/CPU build, or the test-only fixtures where disabled.
  Both environments ran `python -I -B examples/python/inspect_result.py`
  and printed `unknown` as expected.
- **AC-01 PASS.** From the installed synthetic wheel, the fixed-input selected
  worker returned `topics == ['finance']` via `Classifier.classify` and
  `priority == 'urgent'` via `submit(...).result()`. No service or external
  data was required. Focused installed tests exercised separate request
  cancellation, session close and ownership, and one-shot result boundaries.
- **AC-02 PASS.** On the same installed synthetic session, omitting the body
  raised `TypeError` and substituting an invalid synthetic body raised
  `InvalidInputError`. The immediately subsequent valid requests succeeded
  in that same session. The installed suites also checked fail-closed
  no-bundle/default backend behavior, malformed result privacy, invalid
  model inputs, transactional bundle ownership and signed status recovery.

| Installed wheel | SHA-256 |
| --- | --- |
| Ordinary | `2a3f971e838c5ed538d47590eb595704ce71449fde73a5d10f98fff92f88a7ec` |
| Test-only synthetic fixture | `d6a87380477a5bd751072bf38a837e91f973650e29e9dc64cb2f8377e3c7e84d` |

## Linux compatibility evidence retained

Current and prior source `f926c207e8451e3028436e07e05f4d3938cd481c`
have identical Git trees for `bindings/python`
(`31b51024cabb1ca7a943477ac53d959c70dc06f9`), `examples/python`
(`41ca41ca10c2f6cef4c50e31aa88d45c967113b4`), `docs/sdk/python`
(`107e5a97fee942dc9cfee27430326bfce7167b74`), `crates/core/src/runtime`
(`2ccae030733d75843c8749826f356d814c5804b4`) and `crates/core/src/inference`
(`c6bb9ac772752069a31e2246c0986b0ec75465ed`). The core build script,
Python and core Cargo manifests, Python lock, Rust toolchain, shared shim
and pinned backend source check are unchanged. The core changes add
`sdk_v1` to `lib.rs` and change only tests in `email/tests.rs`; the root
lockfile change adds a dependency entry to the C FFI package.

The accepted [installed Linux wheels](quantized-wheel-progress-v1.md),
[shared SDK tests](quantized-python-progress-v1.md) and
[nine technical wheel cases](installed-technical-wheel-v1.md) cover the
shared and AVX2/small-microbatch installed variants, seven nonempty profiles,
fixed/adaptive startup, security-only synthetic classification, binding,
rollback and fork behavior. The accepted independent evidence review saw
the technical case/mask logs and exits. This continuation checked source
identity and rebuilt the current Windows variants. It did not rebuild the
Linux artifacts or rerun those historical cases. The scope is local Python
SDK development and compatibility. Actual-model qualification, model quality,
release, and D005 gate and independent review remain separate.

## Cleanup

Automatic approval review rejected the requested recursive removal of the
new owned `C:/GitHub/fdec032-wheel-verification-20261214` scratch with reason
`blocked by policy`. A separate read-only check confirmed both installed
environments, both wheel files, the Cargo target and the temporary harness
remain at that path. An explicitly approved administrator route to remove
that directory is the restart condition for outstanding objective cleanup.
No alternate removal was attempted.
 The denied FDEC-032 Windows venv at
`C:/Users/Administrator/AppData/Local/FDEmailClassifier/audit-tools/fdec032-quantized-wheel-20261207/venv`,
the three earlier denied FDEC-032 audit-tool paths in
[the original binding checkpoint](python-binding-progress-v1.md), and the
denied original `bindings/python/target` in the
[cancellation checkpoint](individual-cancellation-progress-v1.md) were
retained. D011's four residual directories under
`C:/Users/Administrator/AppData/Local/Temp/2` were also retained.
They are `fdec-d002-pipeline-wc1uuiyn`, `fdec-d002-pipeline-lk0j4lxg`,
`fdec-export-contract-oym1zj6b` and `fdec-export-contract-8e99wdv2`, already
recorded in D011's hash-bound `closure-audit-R001.json`. No cleanup of these
previously denied targets was attempted.
