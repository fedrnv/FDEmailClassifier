# FDEC-304 opt-in CPU Q8 key/value cache

## Implementation and limits

Rust feature `llama-cpp-q8-kv-cache` and Python build feature
`native-cpu-q8-kv-cache` explicitly request Q8_0 K and V runtime caches and
the pinned backend's required Flash Attention for CPU contexts. The default
build remains F16/F16 and a GPU context retains its previous parameters. If a
GPU request explicitly falls back to CPU, the CPU option applies. The option
does not change weights, prompts, thresholds or authorization. It is off by
default and is not qualified for a selected model or real-mail decisions.

The feature rejects recurrent, hybrid, diffusion and MLA models; absent,
empty or composite caches; mismatched effective types; and unavailable Flash
Attention. It checks the allocated simple KV cache after the final context is
created, including noncausal microbatch recreation. This intentionally rejects
some composite caches even if they might be compatible. The implementation uses
internal APIs of the exact source revision already pinned and verified by the
build. The MLA guard avoids a context-inspection assertion, but it does not
protect against every malformed GGUF: an upstream loader can abort before this
guard. GPU behavior and other platforms were inspected in source, not run; the
technical native executions were Linux CPU only, with CUDA disabled.

## Technical execution

The published claim baseline was `5b6a4fc`. The protected v3 source copy was
that archive plus the eight task-scoped candidate files; the final README adds
only a later Linux-qualification clarification. Independent review confirmed
that the seven functional files matched the tested copy. On the authorized CPU
VPS, both baseline and opt-in AVX2 builds used the 512-token physical
microbatch, shared LoRA and synthetic test counters. Separate isolated units
were limited to 9 GiB, zero swap, two CPUs, 128 tasks and no network. Logs,
individual synthetic vectors and generated fragments remain private.

The initial test and its incompatible 8-element-head fixture are retained in
[initial-technical-attempt-v1.md](initial-technical-attempt-v1.md). The revised
tests explicitly rejected that fixture under Q8 without a silent F16 fallback.
They also used a generated all-zero BERT fixture: default native opening
succeeded with no KV memory, while the Q8 build returned `InvalidModel` and
released its file descriptors. A separate null-memory injection exercised the
inspection branch; the rejected BERT case does not prove which internal branch
returned the error. All four combinations of MLA dimensions were checked by the
test-only guard. Composite caches are rejected by source inspection but were not
exercised with a separate composite fixture.

The positive tests used the same random 1,024-feature model and synthetic
adapters, with 256-element attention heads. Both builds completed 512-, 513-
and 700-token causal inputs, repeat calls, two adapter roles, security features,
cancellation and context-limit checks. A separately generated noncausal variant
completed an input above 512 tokens with a verified 2,048-token physical batch.
Test-only inspection observed effective F16/F16 in the baseline and Q8/Q8 plus
Flash Attention in the candidate. Shared-owner counters returned to zero.
The separate baseline `security_features_match_independent_cpu_reference` test
passed its final-128-token reference; the Q8 wide vectors were compared to the
baseline, not to an independent Q8 oracle.

Across the three causal inputs, the maximum absolute difference in the 1,024
security features was 0.023686 and mean absolute difference was 0.007568; the
noncausal maximum was 0.020809. Six pairs of generated fragments and six
termination reasons matched, but all stopped at the token limit: these are not
completed classifier answers. Quantization and forced Flash Attention were
changed together, so this experiment does not isolate their individual effects.
These differences may affect calibrated security decisions and must not be
treated as harmless based on the random fixture.

| One isolated wide-fixture run | Baseline | Q8 cache |
| --- | ---: | ---: |
| Child peak RSS, MiB | 974.87 | 971.86 |
| Unit cgroup peak, MiB | 1,323.00 | 1,125.77 |
| Whole test elapsed, seconds | 10.31 | 10.72 |

The observed process peak differed by only 3.00 MiB. Unit peaks also include
verification, other fixture checks and charged filesystem cache, whose state was
not controlled. These single measurements do not establish a general saving,
speed difference, service capacity or accuracy. No memory maximum, OOM or
OOM-kill event was observed.

## Verification

- `cargo fmt --all -- --check` and `git diff --check` passed locally. The
  no-native configuration-boundary test passed in a separate CPU unit.
- `prepare_v3.py`, `launch_build_v3.py start/finish` and `launch_test_v3.py
  start/finish baseline/q8` staged the code and ran the two matched CPU cases.
  The technical cases included the no-KV and incompatible-head negatives.
- `launch_portable.py start/finish` built and ran the same three technical tests
  with AVX2 off and Q8 cache on, then built the normal Python native extension
  with `native-cpu-q8-kv-cache`. CMake evidence recorded CUDA off. Relative to
  the AVX2 Q8 output, the portable build's maximum absolute feature difference
  was 0.000001848 for causal and 0.000000954 for noncausal inputs; all six
  generated fragments and token-limit reasons matched.
- A separate isolated `test_python_import.py` run imported that extension,
  checked the native API and absence of synthetic exports, and rejected an
  invalid result. The terminal completed successfully; an independent agent
  verified its systemd lifecycle but did not independently repeat its assertions.
- A separate agent reviewed the functional diff and ran
  [independent_recount.py](../scripts/independent_recount.py) in a private
  isolated unit. It checked the matched AVX2 results, terminal/build hashes,
  resource records and CMake configuration, then separately verified the
  portable and Python build evidence. The agent shares this workspace and VPS;
  it did not execute the selected model, establish rights or independently
  qualify accuracy.

No selected weights, actual/historical email, CUDA, pruning, training,
production deployment, model distribution or FDFiles integration was used.
The earlier Q8/Q4 security-decision differences, lack of positive security
evidence and real-mail authority remain open.
