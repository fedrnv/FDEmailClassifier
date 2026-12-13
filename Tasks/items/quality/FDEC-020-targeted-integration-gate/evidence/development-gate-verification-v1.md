# FDEC-020 targeted D003 integration gate

Frozen source: `ce0940e4b8cbe06cf34eeb84570df754cc6d4ff1`.
Git tree: `8c892dc0e9eecbdd587b24c8648b7c19d0966289`.
Published exclusive claim: `dc56135ee7122e3038261f0758e2a196de054beb`.
FDTasks 5.13 policy SHA-256:
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
The claim and closure readiness records bind the final wording, rule sources,
dependency streams and Epic state. The only candidate files changed after
claim are the gate runner, gate documentation and direct synthetic test.

## Local verification

Windows AMD64 build 26100, Git 2.45.1.windows.1, Cargo and Rust 1.98.0.
`$FixturePython` was the isolated CPython 3.13.17 environment with NumPy 2.4.4
and safetensors 0.7.0. `$ToolingPython` was the audited CPython 3.14.5 export
environment with NumPy 2.5.5, safetensors 0.8.0, PyArrow 26.0.1 and GGUF 0.19.0.
`py -3.14 -B training/export/bootstrap.py --opt-in` installed the pinned
tooling and verified the SBOM schema inputs. The gate uses local, synthetic
inputs, counterfactual fixture authority, and owned temporary repositories and
output directories.

The first runner invocation used the CPython 3.13 environment for five groups
that transitively import PyArrow and exited 1. Those groups stopped on missing
PyArrow. The corrected runner uses the repository's existing CPython 3.14
lock for guarded data and release-format tests. Execute results below combine
the unchanged component commands from the initial run and the affected
component commands after the environment correction. Git comparison confirmed
identical component source and fixtures between the initial index tree
`2a4367876708aa11bd05056b8bd5be4157920750` and the final candidate.
The direct interaction group was rerun on its revised test with the additional
Windows compact-storage denial. After the wiring correction, a command-capture check verified the full group
mapping, sanitized environment, time bounds and a nonzero aggregate on injected
failure. The final gate scope
does not count the optional compact test file attempted during recovery as a
passing Windows check. Its two cases intentionally skip on Windows.

| Local command or group | Result |
| --- | --- |
| `$FixturePython -B -m unittest discover -s tests/d003 -p test_contract.py -v` | 3 passed. Strict response parsing feeds the versioned metrics contract. Calibrated uncertainty is retained as abstention. The decoded numerical MLX checkpoint feeds the PEFT exporter and candidate verifier. A changed fixture is rejected, producer bytes match, and documented weight rights remain required. Windows compact-storage admission rejects before writing. |
| `$ToolingPython -B -m unittest discover -s training/baseline/tests -p test_baseline.py -v` | 12 passed. Pinned stock loader and output protocol, label/rights replay, revocation, static diagnostics and output preservation. |
| `$ToolingPython -B -m unittest discover -s training/finetune/tests -p test_finetune.py -v` | 20 passed. Deterministic software resume, checkpoint tamper detection and recovery, role isolation and current source rights. |
| `$ToolingPython -B -m unittest discover -s training/eval/tests -p test_evaluation.py -v` | 10 passed. Multilingual arithmetic, masks, unresolved security decisions, revocation and prior report preservation. |
| `$ToolingPython -B -m unittest discover -s training/calibration/tests -p test_calibration.py -v` | 8 passed and 1 documented POSIX-only skip. Validation/test separation, thresholds, unknown scores and current signed authority. |
| `cargo test --offline --locked -p fdemailclassifier-core schema::calibration::` | 3 passed. Matched the shared Python decision vectors and rejected invalid bands and probability claims. |
| `$FixturePython -B -m unittest discover -s training/finetune/mlx_tests -p test_handoff.py -v` | 14 passed. Real local CLI prepares and inspects numerical handoff, rejects missing training data, missing operator confirmation and changed artifacts, then verifies an intact returned checkpoint. The numerical result grants no completion notice, trained-model use, or public weight right. |
| `$ToolingPython -B -m unittest discover -s training/export/tests -p test_export.py -v` | 6 passed. Actual numerical safetensors and GGUF files round-trip. Tested default-deny and isolated counterfactual rights, malformed artifacts, signed-lineage mismatch and preservation of existing candidate bytes. |
| `$ToolingPython -B training/export/verify-schema-inputs.py` | PASS. Exact official CycloneDX schema inputs match the recorded tooling identities. |
| `$FixturePython -B -m unittest discover -s Tasks/items/ai/FDEC-314-q5-three-gib-cpu-budget/scripts -p "test_budget_*.py" -v` | 15 passed. Synthetic resource accounting, exact gate/manifest identity, bounded failure/terminal states and tamper rejection. No Q5 model or VPS was used for this check. |

## Retained dependency observations

The closure proof binds the accepted historical evidence by path and SHA-256.

- FDEC-015 measured the stock baseline on its specified reviewed cohort.
  The current gate checks the interfaces with synthetic data. Reported
  historical measurements apply to the original cohort only.
- FDEC-016 recorded a prior four-update numerical LoRA CPU run with exact
  optimizer/RNG replay. The checked CPU trainer, checkpoint and runtime profile
  files are unchanged since `a90c2962f4da816ae8807fc8e8b530f337c2b0fe`.
- FDEC-019 recorded a separate tiny random-tensor complete Qwen3 inference
  round trip using actual CPU loader and converter builds. The format, numerical
  probe, runtime and runtime profile paths are unchanged since
  `6e4b1c949329e3dab993bba2ae6d06ab896c921f`. The current gate exercised actual
  container I/O and release policies. The prior full model and SBOM validation
  retain their historical scope.
- FDEC-087 recorded an authenticated Apple M4 numerical run and original
  Windows readback. The training paths match `7d16cf1d41ad43b1a2d2a8c7e1e28dfffbcff041`
  and the current Windows tests cover the published numerical handoff.
- FDEC-251 exercised the positive compact guarded-consumer and calibration
  cases on private POSIX fixture storage. The covered compact test, storage,
  replay, training/held-out admission, export lineage and calibration sources
  match `86ec048f98095384d69f88d2253755d573a0ab0d`. Windows covers its rejection
  path and the existing unpacked guarded path.
- FDEC-262 and FDEC-263 ran public stock CPU parity and loader checks on
  synthetic input. The stock snapshot profile and the covered encoder and loader
  implementation paths match their closing source revisions
  `93f2a3317f2606f33b7a1533d3d7b0968b6178a9` and
  `eb6e80d50866beabe3415a0273fd334290388e8f`. The measured values apply to
  the previously observed inputs and runtime. Current loader contract cases use
  test doubles.
- FDEC-314 recorded independently checked bounded Q5 memory-budget cases
  under Linux for its exact protected manifest, build, corpus, and resources.
  The control and test paths match `cec102be3bec563b4e2e875436bfdc2fcdcd6f53`.
  Current results cover synthetic control behavior without repeating the
  historical Q5 memory measurement or extending its scope.

- FDEC-315 and FDEC-316 retain independently checked selected Python roles and
  one-vCPU comparisons on their invented inputs. Their covered probe/controller
  and native selected-runtime paths match their closing source revisions
  `21a8353eac60902e2ad7e0c93b65bacf46456608` and
  `2cacb845627a4d2b7dec765d6a2a2f41a0be2e41`. The FDEC-315 older full
  profile and guard controls lack nonce-bound process receipts. The gate
  carries these limited observations forward and performs no live selected
  model or resource measurement.

## Gate verdict

AC-01 PASS. The current targeted changed-area and direct interaction checks
support synthetic D003 development acceptance on the frozen candidate.
AC-02 PASS. Missing or altered inputs, stale rights, invalid classifications,
missing operator confirmation and changed exports fail closed. Existing
output and intact originating fixtures retain their verified bytes.

The owner authorized development acceptance using reproducible synthetic inputs.
Actual Apple execution, selected historical trained-artifact admission, real-mail
quality, phishing reliability, real-data training, current production rights,
model activation, CUDA, and release remain separate. The unchanged historical
records retain their own scopes. FDEC-021 is the independent acceptance task.

The local suite disposed of its generated fixture directories. Gate-specific
verification tools, logs and build products reside outside tracked content.
The original checkout's existing untracked paths were preserved. Allocation
is pending the separately qualified local allocator.
