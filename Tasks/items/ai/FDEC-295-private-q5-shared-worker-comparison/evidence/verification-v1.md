# FDEC-295 private Q5 shared-worker comparison

## Scope and candidate

The owner prioritizes optimization before FDFiles integration and excludes
pruning and CUDA. On the authorized Linux CPU VPS, the pinned FDEC-267
quantizer created a separate private Q5_K_M derivative from the exact selected
original F16 shared base, with two threads and no importance matrix, training,
real mail or historical calibration samples. Original files, both manifest
adapters, tool and metadata were checked before and after. The unchanged
security-head calibration parameters were used only during inference.
The [scope assessment](private-scope-assessment-v1.md) records independent
review of this specific operation; it is not legal or production authorization.

The original base was 1,439.4 MiB, the Q8 base 767.5 MiB, and the Q5 base
525.8 MiB: this Q5 file is approximately 31.5% smaller than Q8. Inspection
confirmed the same architecture, tokenizer/config metadata, tensor names,
shapes and counts as the original and file type 17. The selected candidate
contained 169 Q5_K, 29 Q6_K and 113 F32 tensors. This is a mixed format, not a
claim that every tensor has the same precision. Weights, private identities,
individual examples, outputs, vectors and credentials remain protected.

## Technical and worker checks

A separate random technical fixture was converted first and structurally
inspected using a pinned source-only GGUF reader without cached bytecode. Its
small dimensions caused fallback to Q5_1 and Q8_0, with F32 tensors; it had no
Q5_K tensors. The low-level probe checked distinct adapter effects, repeated
context behavior and 52 native records without a native error. All 52 random
generations were unfinished; the fixture does not establish completed answers,
Q5_K kernel qualification, production guard behavior or classifier quality.

For the selected candidate, an isolated copy of published source `042853b`
received a narrowly scoped `#[cfg(test)]` Q5 format overlay and test probe.
No production format support or accepted source was changed. A separate
private exact-tuple list bound the Q5 base to each authenticated adapter and
the unadapted security role. Root-private synthetic grants and observations
were test fixtures, not a real-mail grant. The default build rejected all three
tuples and its request failed before native decode. The private test build
executed the full selected worker, original prompt, security heads and
calibration on the same 24 invented FDEC-294 inputs, using context 2048,
two CPU threads, one request attempt and the full physical microbatch. All 24
returned strict-schema classified results with no recorded request errors;
each request entered native generation twice. The counter records calls, not
individual provider completion or absence of route fallback.

## Matched Q5 and Q8 observations

The Q8 column is the retained FDEC-294 full-profile worker case on the same
invented inputs; these are sequential, single-host observations, not controlled
capacity or throughput benchmarks. Child peak RSS can include verification
subprocesses; cgroup peak includes those processes and charged filesystem
cache. Cache state and verification work differed between the two runs.

| Observation | Q8 | Q5 |
| --- | ---: | ---: |
| Base file, MiB | 767.5 | 525.8 |
| Retained snapshot accounting, MiB | 806.1 | 564.4 |
| Child peak RSS, MiB | 1,682.5 | 1,446.5 |
| Unit cgroup peak, MiB | 1,736.9 | 3,269.7 |
| Median valid request, seconds | 10.565 | 8.794 |
| Valid full results | 24/24 | 24/24 |

The observed child peak was about 14.0% lower and median request time about
16.8% lower for Q5. The cgroup peak was higher for Q5, so these results do not
establish that a service will fit in a particular amount of memory. Setup
observations were 2.901/9.106 seconds for Q8/Q5 preparation and 0.971/0.824
seconds for startup; their different cache and verification conditions prevent
a general startup comparison. No OOM, OOM-kill or cgroup memory-max event was
recorded in either completed worker case.

Of 24 paired valid results, 23 complete results and 23 topic sets matched;
status, priority and suggested action matched 24/24. All 72 spam, phishing and
malware decisions matched between Q8 and Q5. On the eight examples intended to
represent phishing, phishing was unknown eight times; on the eight intended
spam examples, spam was unknown eight times. Malware was unknown on all 24.
No positive security assessment occurred. These labels are author intentions,
not independent ground truth. Matching this small set does not establish
accuracy, protection or real-mail permission. FDEC-280 also observed one Q8
spam unknown-to-clear change against F16 on an ordinary invented example, and
FDEC-273 observed separate Q4 phishing unknown-to-clear changes; neither
finding is resolved by this comparison.

## Verification and retained failures

| AC | Evidence and result |
| --- | --- |
| AC-01 | Independent bounded-scope review; `launch_technical_v2_conversion.py`, `launch_technical_inspection.py`, `launch_selected_conversion.py` and `launch_selected_inspection.py` used isolated units, protected provenance and the source-only reader. One distinct selected Q5 candidate was produced and its original inputs rechecked. |
| AC-02 | `launch_technical_probe.py`, `launch_worker_preparation.py`, `launch_worker_build.py`, then `launch_worker_case.py 0` and `launch_worker_case.py 7` exercised the technical fixture, test-only source, default denial and full selected worker. Units used 9 GiB cgroup memory maximum, zero swap, at most two CPUs, 128 tasks, private networking, restricted socket families and bounded runtime. |
| AC-03 | `aggregate.py` recomputed the protected paired results and resources; a separate agent ran `independent_worker_recount.py` in an isolated unit and returned PASS for both cases, provenance, all paired fields and security transitions. The agent shared this workspace and VPS and did not rerun inference or establish rights. |

The first technical conversion attempt stopped before starting the quantizer:
an older verifier rejected existing hard links in the original cache. Its
failed unit, stderr and reconciliation are retained privately. The corrected
v2 verifier hashes the read-only originals and checked tools without modifying
links, and ran as a distinct attempt. The first aggregate attempt stopped
before reading results due to a missing `stat` import; its stderr is retained.
The corrected `aggregate.py` was transferred as `aggregate-v2.py` and ran in
the bounded `fdec295-aggregate` unit. Neither failure required rerunning
model inference. Local Python syntax and overlay checks passed; the generated
source archive was hash-verified on the VPS and its owned 26,951,680-byte
temporary copy was removed from C: after transfer. Two actual native build
configurations were checked for shared LoRA and AVX2 with small microbatch and
Vulkan disabled. Individual records and all protected proofs remain on the VPS.

There was no real mail, threshold change, model redistribution, deployment,
FDFiles integration, production format admission or release decision. Q5
requires its own production guard, rights, quality and integration checks if
it is chosen later; the observed category difference and security abstentions
remain open.
