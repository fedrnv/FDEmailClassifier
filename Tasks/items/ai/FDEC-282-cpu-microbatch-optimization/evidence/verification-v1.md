# FDEC-282 verification

## Scope and implementation

The opt-in Rust feature `llama-cpp-small-ubatch` and Python build feature
`native-cpu-small-ubatch` cap the CPU physical microbatch at 512 tokens while
retaining the configured context and logical batch. Default and GPU behavior
are unchanged. For non-causal attention, the native adapter recreates the
context with the full physical batch before inference; failed initialization
remains an error. Portable and AVX2 builds compose with the option. This is a
build-time option, not a change to the model weights or security thresholds.

## Technical validation

- Linux baseline, portable opt-in and AVX2 opt-in builds passed the random
  technical-model comparisons, including actual inputs of 512, 513, 600 and
  700 tokens, feature reference tolerance, repeated execution, generation,
  context limit and cancellation. The non-causal random fixture exercised a
  long logical batch safely. Windows opt-in passed both technical tests.
- Existing CPU generation/boundary and independent security-feature tests
  passed on both Linux and Windows against the opt-in build. The Windows
  no-native configuration test and `cargo fmt --all -- --check` passed.
- The first Windows native build failed in MSBuild `GetOutOfDateItems`; the
  full error was truncated and the cause was not established. A fresh build
  in a shorter target path passed the two tests. Its PowerShell `Tee-Object`
  wrapper reported exit 1 despite the displayed passing tests; invoking the
  compiled test executable directly returned exit 0 with both tests passing.
- The first diagnostic token-counter variant was not executed. The second
  failed compilation because existing upstream deprecation warnings were
  promoted to errors; the corrected third variant built and was used. These
  are technical fixtures and diagnostics, not user mail.

## Protected selected-model comparison

The scoped assessment in `private-comparison-assessment-v1.md` permits only
this private, invented-input comparison. A separately built AVX2 CPU opt-in
artifact was compared with the full-microbatch baseline for each selected F16,
Q8 and Q4 format. The prior baseline results were retained for the short cases;
the long cases used the same newly authored input and matched baseline build.
Build/source and protected artifact identities were checked before and after,
using private attestations. This is a trusted local build, not an independently
reproduced build. The diagnostic invoked the pinned native tokenizer: across
all three formats, each provider counted 1,449 tokens and the base encoder 729
tokens for the long input. The limit therefore exercised actual splitting.

All 72 paired complete wire results for 24 short invented inputs across the
three formats matched, as did all three long-input pairs. Security head
decisions were unchanged in these comparisons. A separate agent independently
recounted the retained results and checked the aggregate. This is not a proof
of equal logits or features for arbitrary inputs, nor a real-mail quality or
model-admission assessment.

Each value below is one bounded sequential observation; MiB is 2^20 bytes.
Process peak RSS and cgroup peak include different accounting, and cgroup
figures may include charged file cache. Baseline and opt-in cache states were
not controlled. Short timings are medians over 24 cases; long timing is one
request. They are not capacity guarantees or statistically stable speed tests.

| Input / format | Peak RSS baseline → opt-in, MiB | Cgroup peak baseline → opt-in, MiB | Time baseline → opt-in, s |
| --- | ---: | ---: | ---: |
| Short F16 | 4682.0 → 4641.4 | 4698.5 → 7135.8 | 9.793 → 10.025 |
| Short Q8 | 2948.3 → 2907.1 | 2958.0 → 3016.4 | 9.422 → 9.391 |
| Short Q4 | 2189.0 → 2140.4 | 2195.3 → 2861.4 | 7.309 → 7.290 |
| Long F16 | 5581.7 → 5332.9 | 6853.3 → 5999.6 | 22.783 → 23.457 |
| Long Q8 | 3853.0 → 3598.7 | 5603.7 → 4924.0 | 22.573 → 22.858 |
| Long Q4 | 3089.9 → 2833.5 | 3547.9 → 4054.4 | 18.331 → 17.519 |

Long-input RSS decreased by 248.8–256.4 MiB in these observations, while
cgroup results were mixed. No out-of-memory or cgroup memory-max event occurred
in the checked runs. The option remains off by default; these observations do
not justify a general memory-saving or speed guarantee.

## Cleanup and limits

The three task-owned comparison roots used independent copies, rather than
hardlinks to original weights. After verification and independent recount,
the guarded cleanup removed 27 verified task-owned copies, 21,800,964,288
logical bytes; observed available VPS space increased by 21,801,041,920 bytes.
Original artifacts and protected evidence remain. Measurements and private
identities are retained on the protected VPS; no model, mail, private input,
individual output or key is published here.

After an independent read-only review and a check for active builders, the
guarded Windows cleanup removed two FDEC-282 build directories and two
hash-verified disposable files. The observed C: free-space increase was
456,896,512 bytes. No concurrent build was started during cleanup. Shared
targets, prior task workspaces and original model artifacts were retained.

No CUDA, pruning, real or historical mail, training, production deployment,
distribution or FDFiles integration was performed. The earlier security
uncertainty-band finding remains open and is not resolved by matching wire
results on this small invented corpus.
