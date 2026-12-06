# FDEC-307 synthetic Q5_K native execution

## Fixture and scope

The authorized Linux CPU VPS expanded the public random F16/F32 technical
model, not trained weights, into a 1,024-feature synthetic F16 model and
quantized that separate file with the pinned CPU quantizer. The generator
re-read and compared every expanded tensor, the original tokenizer and every
Qwen3 configuration value to the expected transformation. Inspection then
confirmed that the F16 and Q5 files have matching tokenizer, architecture
configuration, tensor names and shapes. The Q5_K_M file contains five Q5_K,
three Q6_K and five F32 tensors. F16 and Q5 sizes were 320.42 and 133.91 MiB;
these artificial tiled weights are not representative compression estimates.

The [first preparation attempt](fixture-attempt-v1.md) rejected an incorrectly
copied cleaner checksum before loading the GGUF package or creating a model.
The corrected separate v2 attempt completed with all source, tool, adapter and
reader checks before and after; no memory maximum or OOM event was recorded.
The fixture's protected report and files remain on the VPS. No user mail,
trained weights, production grant, redistribution, pruning, CUDA or FDFiles
integration was involved.

## Native observations

An isolated source copy from published claim `52fb5ca` was instrumented only
for synthetic tests. A test-only scheduler callback counted completed CPU graph
`MUL_MAT` operations whose first operand has type Q5_K. It counted five such
nodes on each of seven feature calls covering base/A/base/B/base/A/B. The
counter does not identify which of the five inspected Q5_K matrices ran and
does not identify the CPU's specific vec-dot implementation. F16 feature calls
and denied default calls counted zero Q5_K nodes. The same Q5 callback also
recorded nonzero counts during both native general decodes and the security
feature operation.

With a separate exact technical-only guard list and synthetic signed records,
all three shared roles ran; both adapters independently differed from the base,
repeated outputs were stable, and the base remained unchanged across adapter
switches. All observed feature values and F16/Q5 differences were finite. The
maximum absolute F16-to-Q5 differences were 0.269785, 0.299847 and 0.302347 for
the two general roles and unadapted base respectively. These are random-model
diagnostic observations, not accuracy thresholds or a claim about real data.
The two general decodes both returned `SafeFallback` / `Abstained` after one
attempt; they did not demonstrate useful classification. The security feature
operation returned the expected unadapted synthetic vector. Pre-cancel and the
synthetic cancellation after loading the base released the native owners.

The default test build rejected all three technical Q5 tuples before general
decode or Q5_K graph work. A separate normal build without the technical list
and synthetic feature did not contain the observer marker, test tuple or test
counter; its native CMake test counter was OFF. The existing public product
source, guard policy and security thresholds were not changed.

## Checks and review

- `test_instrument.py` passed narrow overlay, unexpected-source and duplicate
  rejection checks. `test_check_probe.py` rejected missing, duplicated and
  wrong-mode test results. `test_controller.py` passed saved-finish recovery
  and rejection of a prior proof bound to a different runner.
- The pinned `native_driver.py` started and reconciled exactly one `default`,
  `qualified` and `normal` unit sequentially. Each had private networking,
  restricted socket families, a 9 GiB memory ceiling, zero swap, at most two
  CPUs, a 128-task limit and core dumps disabled. All terminal records report
  success, and no maximum/OOM/OOM-kill event was recorded. The unit memory peaks
  include compilation and are not inference capacity estimates.
- Both test units ran exactly one intended test; their mode markers, source and
  fixture manifests, synthetic guard and logs were checked. CPU builds used
  shared LoRA and the 512-token microbatch, with CUDA, Metal and Vulkan off.
  The F16 and Q5 model files, source tree, adapters and guard were rechecked.
- Independent agent `/root/integration_gap_review` reviewed the generator,
  overlay, probe and controller, then read the finished evidence without
  rerunning the model. It confirmed the three stages, matched aggregates,
  fallback outcomes and limits. It shares this host and workspace. The retained
  source, runner and logs are hash-bound, but the test executable and CMake
  configuration were not hashed at the instant of execution; their authenticity
  remains within the trusted VPS boundary.

AC-01 is supported by deterministic expansion and GGUF inspection; AC-02 by
the default-deny and qualified native runs and the ordinary-library check;
AC-03 by the paired feature measurements and independent review. This does
not establish trained-model quality, positive security detection, current
rights, model admission, service capacity or release readiness. Prior Q5/Q8
security abstentions and unknown-to-clear changes remain open.
