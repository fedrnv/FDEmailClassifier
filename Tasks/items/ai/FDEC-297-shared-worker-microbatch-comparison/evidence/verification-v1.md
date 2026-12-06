# FDEC-297 shared Q8 worker microbatch comparison

## Scope and implementation

The owner prioritizes optimization before FDFiles integration and excludes
pruning and CUDA. On the authorized Linux CPU VPS, this private diagnostic
compared the exact selected shared Q8 base, both authenticated manifest
adapters, original prompt, security heads and calibration with context 2048,
two CPU threads, one request attempt and all three roles. The two private
test builds used the same checked source and flags except the existing
`llama-cpp-small-ubatch` feature. CMake configuration and native compiler
definitions confirmed AVX2, shared LoRA and test counters in both, the
512-token option only in the smaller build, and CUDA, Metal and Vulkan off.
No production source, weights, thresholds, or accepted artifacts were changed.

The isolated source copy included only a test probe and diagnostic statements
for request index, role, token count, context limit, effective native
microbatch and native return status; line endings in the copied native shim
were normalized to LF. Neither text, vectors nor individual results were
published. The 24 short inputs and one long input were invented, not actual or
historical mail. The long input was checked against both retained FDEC-282
copies, their before/after checks and the protected token-report/progress
chain. This chain is local protected evidence, not an independent public
signature of the private input. The [scope assessment](private-scope-assessment-v1.md)
documents a separate engineering review; it is not legal or production-use
authorization. Test-only signed grants are not real-use grants.

## Observations

Both fresh, instrumented worker configurations returned 25/25 strict-schema
results, with no request errors or unrun cases. All 25 complete results,
topic sets, priorities, statuses and suggested actions matched; all 75 paired
spam, phishing and malware decisions matched. Each request entered native
generation twice; the counter does not independently prove both provider
completions or absence of route fallback. This was a fresh baseline with the
same diagnostic instrumentation, not a byte-identical reuse of FDEC-294's
earlier binary or a proof that logits or features match in general.

For the long input, all three roles reached successful native decode with more
than 512 tokens. Their observed context microbatch limits were 2048 in the
baseline and 512 in the smaller build; the selected model reported causal
attention for these roles. Successful decode above the effective limit makes
the smaller configuration eligible for backend splitting, but this diagnostic
did not count the backend's internal chunks. A separate random non-causal
technical fixture exercised the existing full-microbatch fallback.

| Observation, one sequential run per mode | Full microbatch | 512-token microbatch |
| --- | ---: | ---: |
| Child peak RSS, MiB | 2,584.3 | 2,330.1 |
| Unit cgroup peak, MiB | 2,640.1 | 2,385.1 |
| Median of 24 short requests, seconds | 10.698 | 10.902 |
| Long request, seconds | 24.888 | 25.326 |
| Valid complete results | 25/25 | 25/25 |

Observed peaks were approximately 254.1 MiB (9.8%) lower for child RSS and
255.1 MiB (9.7%) lower for the unit cgroup. The long input contributes to
these peaks. Child RSS can include verification subprocesses; cgroup memory
also includes charged filesystem cache, whose state was not controlled.
These single sequential measurements do not establish service capacity or a
statistically reliable latency difference. No OOM, OOM-kill or cgroup maximum
event was recorded. The feature remains an opt-in build option; these results
alone do not authorize a default change or real-mail processing.

On the eight examples intended to represent phishing, phishing was unknown
eight times in each mode; on the eight intended spam examples, spam was
unknown eight times. Malware was unknown on all 24 short examples. Intended
groups are not independently validated labels and no positive security
assessment was produced. FDEC-280's Q8 spam unknown-to-clear change versus
F16 and the earlier Q4 phishing changes remain unresolved. Agreement on these
examples does not establish accuracy, protection, current rights or release
readiness.

## Verification and retained failure

| AC | Local evidence |
| --- | --- |
| AC-01 | Independent bounded-scope assessment; verified source/lineage, protected inputs and test-only guard before and after each case. The unqualified build rejected its control request before native decode. The isolated small build passed the existing random shared-model long-input and non-causal fallback test. Per-role native instrumentation recorded actual context limits and decode outcomes. |
| AC-02 | `controller.py prepare`, `build`, `default`, `baseline` and `small` ran sequentially in separate private systemd units with 9 GiB memory maximum, zero swap, at most two CPUs, 128 tasks, private networking, restricted socket families and bounded runtime. Each completed stage has a protected terminal proof. `aggregate.py` checked the strict result parser, 25 paired worker records, native diagnostics, case/build/provenance hashes and resource events. |
| AC-03 | A separate agent used `independent_recount.py` in an isolated unit to recount the protected wire results, schema, native events, stage proofs and resource summaries. It returned PASS, and retained a private terminal proof and recount. It shares this workspace and VPS, did not rerun inference or independently rehash the full model weights, and does not establish rights. |

`python -B Tasks/items/ai/FDEC-297-shared-worker-microbatch-comparison/scripts/test_private_harness.py`
passed local syntax, isolated overlay, CRLF, isolation-entrypoint and diagnostic
parser checks. The first preparation attempt failed before reading model data
because a helper lookup used the wrong module level; its unit, marker and
private stderr are retained, and the changed v2 attempt and mock test are
documented in [preparation-attempt-v1.md](preparation-attempt-v1.md). No failed
model inference was retried. The v2 source, builds, synthetic observations and
individual outputs remain protected on the VPS; the original inputs and prior
evidence were preserved.
