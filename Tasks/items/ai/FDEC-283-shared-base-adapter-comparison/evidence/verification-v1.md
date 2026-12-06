# FDEC-283 shared-base adapter comparison

## Result and boundary

On one owner-authorized CPU VPS, a closed diagnostic loaded the authenticated
base once, applied each of the two authenticated selected LoRA adapters at
scale 1.0 in a separate context, and kept a third context unadapted for security
features. Its comparison loaded the same base and both original merged provider
models separately. This was a low-level diagnostic, not the Rust production
model guard or the complete selected-classifier routing path. It used the
existing 24 invented inputs, never real or historical mail. Exact components,
inputs, outputs and vectors remain root-private; this document reports only
aggregates. Source candidate was the published claim `a8ab6ca`; developer rules
are FDTasks 5.7 while native admission retains its qualified 5.6 boundary.

Both providers returned 24/24 valid strict-schema results in each mode. All
48 paired raw native results, including completion and status codes, were
identical. For each provider, both repeated calls in each mode matched that
provider's first valid raw result after the other context had been used. No
native error, unfinished response or schema failure was recorded in these
48 pairs or in the repeated calls. This compares individual providers, not the
complete classifier's routing or final combined result.

On one invented input, all 1,024 unadapted security features were finite and
identical before and after the provider calls in each mode and between modes;
the recorded maximum absolute difference was zero, below the chosen 0.002
tolerance. This is a limited context-isolation observation, not a comparison
of specialist decisions over the corpus or evidence of security accuracy.

## Bounded measurements

One sequential observation was made for each mode, in the order separate then
shared, using two CPU threads, 2,048 context tokens, greedy decoding, up to 512
generated tokens and no swap. MiB means 2^20 bytes. Request time is the median
of 48 provider calls per mode; it is not end-to-end classifier latency or a
throughput estimate. Preparation measures copying and sealing the three
mode-specific inputs after initial verification; startup measures the native
probe's model/context creation and input setup. These single observations do
not establish statistical confidence or service capacity.

| Observation | Three separate models | Shared base and two adapters |
| --- | ---: | ---: |
| Child process peak RSS | 4,659.9 MiB | 2,343.4 MiB |
| Cgroup peak | 4,699.1 MiB | 2,400.2 MiB |
| Median provider request | 4.809 s | 5.381 s |
| Snapshot preparation | 3.661 s | 1.466 s |
| Native probe startup | 0.994 s | 0.530 s |

The observed process RSS fell by 49.71%; the median provider call rose by
11.90%. Cgroup peak includes the supervisor, verification of all selected
files, anonymous snapshots and charged file cache; it fell by 48.92% in this
run. Cache state and execution order were not controlled. Neither cgroup peak
nor child RSS alone represents the memory needed by a complete service. These
figures are for F16 models; they do not establish the result for a quantized
base with adapters.

## Verification

- The [scope assessment](private-comparison-assessment-v1.md) and a separate
  agent session reviewed private use, context lifetimes, memory accounting and
  the diagnostic. This review shares the workspace and host and is not an
  external legal opinion.
- The exact base, two adapters, two merged providers and contract were bound to
  the authenticated manifest, checked before and after, and copied into
  immutable sealed anonymous files for each isolated CPU case. The VPS units
  used a 9 GiB cgroup maximum, two-CPU quota, 128-task maximum, private network,
  restricted socket families, zero swap and bounded runtime. No OOM, OOM-kill
  or memory-max event occurred. Hashes of private weights are not published.
- The native shim's untrusted-span check was invoked for the invented inputs,
  but the Rust identity/authority guard was not. All selected `tokenizer.*`
  GGUF metadata fields matched between base and merged models (13 fields). A
  separate read-only review found Qwen3 architecture throughout and no applicable
  name/preprocessor-specific special-attribute branch in the pinned backend.
  These checks do not prove all possible tokenizations equivalent.
- Two distinct nonzero rank-2 technical LoRA files on a random-weight model
  demonstrated different finite logits for base, adapter A and adapter B;
  A, B and base logits remained repeatable after context switches. The guarded
  technical corpus run passed before selected-model runs. An independent agent
  separately recounted the four protected binary series and the published
  aggregate; `independent_recount.py` returned PASS.
- The separately isolated `test_invalid_adapter.py` passed its positive load
  control and rejected a corrupt GGUF adapter in both positions before writing
  output. `test_stage_adapters.py` passed three receiver tests;
  `test_seals.py` passed two identity/sealing tests; `test_aggregate.py` passed
  four binary/accounting tests; and `test_unit_state.py` passed terminal-unit
  reconciliation checks. Python harnesses and the private probe were bound to
  their checked source and artifact identities before and after the matrix.
- The [preflight recovery record](preflight-recovery-v1.md) describes the
  Python compatibility failure, its changed candidate and the unrelated
  reviewer interpreter crash. Earlier attempts are retained privately.

The comparison supports implementing and testing a shared-base mode as a next
step. It does not establish accuracy on real mail, authority to process it,
public redistribution, a production configuration, release readiness or
FDFiles integration. Existing rights and security-quality gates remain open.
