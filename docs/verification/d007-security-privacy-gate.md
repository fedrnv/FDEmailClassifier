# D007 local integration gate

Use the full candidate SHA in clean Windows x64 MSVC and Linux x86_64
checkouts with Rust and Cargo 1.98.0. Record the SHA, tree, governing policy
and inputs. Keep disposable outputs outside the checkout. Use synthetic
inputs and the admitted technical CPU fixture. Release authorization and a
clean advisory verdict are separate from this development gate.

## Windows privacy, coverage and contracts

Use an owned, cleanable Cargo target and CPython 3.13.

    cargo test --locked --offline -p fdemailclassifier-core --test security
    cargo test --locked --offline -p fdemailclassifier-core --lib prompt_matches_training_and_escapes_role_markers
    cargo test --locked --offline -p fdemailclassifier-core --lib rejected_activation_releases_candidate_without_changing_active_snapshot
    python -B -m unittest discover -s training/eval/languages -v
    powershell -NoProfile -File tests/compatibility/verify-windows.ps1 -Scratch <empty-scratch> -ContractsOnly

Check inert extracted text, redacted errors, prompt delimiters and unchanged
active-model state. The language tests must emit all 119 buckets without
promoting technical evidence to verified model quality. Bad inputs must
preserve the existing report. The compatibility runner rejects synthetic
incompatible v1 copies and rechecks the originals.

Use the [public compatibility matrix](../compatibility/README.md) for the
full Windows runtime check and Linux ABI check, and run the [D006 Windows
local service gate](d006-service-gate.md) for synthetic HTTP boundaries.
Any reused run requires compared candidate inputs, harnesses, toolchain,
environment and fixtures, with the original observations linked in evidence.

## Locked inventory and scanner

Follow the [Cargo review commands](../legal/cargo-supply-chain-review.md).
Export the locked SBOM twice, compare the emitted bytes and validate the
CycloneDX schema and graph references. Exercise occupied and missing output
paths. Run the verified scanner over both feature configurations for each
distribution and check the advisory, bans, licenses and sources verdicts.
Exercise the wrong scanner digest and wrong advisory revision guards. Compare
the three lockfiles before and after.

Record the scanner's fail-closed verdict and the Dalek and PyO3 dispositions
with their exact advisory snapshot. Scanner errors before all six invocations
or new findings require investigation before gate acceptance.

## Linux CPU and source package

Use the admitted synthetic fixture, generator, llama.cpp source and exact
release-mode harness in the [native CPU profile](../performance/native-cpu-profile.md).
Exercise its invalid-fixture preservation case. Reuse measured observations
only when the compiled source and inputs, benchmark recipe and toolchain
match, and record the original environment and elapsed measurements.

With the locked offline Cargo cache available, reproduce the [SDK archive
recipe](../release/rust-sdk-checksum.md) twice at the current candidate SHA.
Compare the archive bytes and verify the internal SHA256SUMS manifest. Check
that BUILD-INPUTS.txt identifies the candidate. Verify that both mandatory
Windows notices occur exactly once in the archive and checksum manifest and
match the corresponding Git blobs. Build the offline SDK consumer from
the extraction. Exercise malformed revision and occupied-output rejection,
requiring explicit diagnostics and preserved archive bytes.

Record the scoped results and the AC-02 preservation observations in the
FDEC-048 evidence. Clean the owned scratch after use.
