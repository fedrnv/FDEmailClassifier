# FDEC-287 quantized shared-base comparison

## Scope and result

The owner-authorized private CPU diagnostic compared the exact F16 base and
its FDEC-267 Q8_0 and Q4_K_M base derivatives with the same two authenticated
selected LoRA adapters, each in its own context at scale 1.0, plus an unadapted
security context. The 24 inputs were the same newly invented FDEC-280 examples,
not real or historical mail. This is the FDEC-283 standalone diagnostic, not
the FDEC-286 Rust bridge, the guarded selected classifier, or a full service.
Its low-level span check is not the production identity/authority guard.
Individual inputs, outputs, vectors, model identities and weights remain private.

All six isolated units completed successfully, including three random-model
technical preflights. The same probe mode first checked finite, distinct
base/A/B logits and interleaved repeatability for every format, including the
actual Q4_K_M candidate, before writing the 24 paired provider results. On the
random Q4_K_M fixture, width 32 forced fallback to Q5_0/Q8_0 tensors; it is not
a direct technical test of Q4_K kernels. The independently bound FDEC-267
inspection confirmed Q4_K tensors in the actual Q4 base used by the Q4 case.

## Provider results

Each provider ran 24 samples; counts below exclude the four extra context-order
repeat calls. Q8 and F16 both returned 48/48 completed strict-schema responses.
Q4 returned 47/48: one provider-1234 response was invalid-schema. No native
error or unfinished response was recorded. For the repeated first input, both
providers matched their own first raw result twice in every format; the two
Q4 provider-1234 repeats matched an invalid-schema response, so neither counts
as a valid repeat.

| Candidate compared with F16 | Provider 833 equal valid raw / valid pairs | Provider 1234 equal valid raw / valid pairs |
| --- | ---: | ---: |
| Q8_0 | 24 / 24 | 24 / 24 |
| Q4_K_M | 21 / 24 | 20 / 23 |

Parsed strict-schema equality had the same counts as raw equality. The invalid
Q4 result and repeat failures are retained in the protected records; they are
not counted as matching valid answers. This compares individual providers,
not the complete combined classifier or accuracy on independently labelled mail.

## Memory and time on one VPS

Each row is one sequential two-CPU case, with a 2,048-token context, greedy
decoding, no swap and up to 512 output tokens. Values are MiB (2^20 bytes),
except seconds. The median covers 48 provider calls per case. Startup includes
the same six base/A/B adapter-effect logit checks in all three cases.

| Base | Base plus adapters, MiB | Child peak RSS, MiB | Cgroup peak, MiB | Median provider call, s |
| --- | ---: | ---: | ---: | ---: |
| F16 | 1,478.0 | 2,346.0 | 2,404.4 | 5.338 |
| Q8_0 | 806.0 | 1,678.2 | 1,733.8 | 5.161 |
| Q4_K_M | 500.3 | 1,380.8 | 1,435.2 | 4.142 |

Relative to F16, these cgroup peaks were approximately 27.9% lower for Q8
and 40.3% lower for Q4. Input verification, sealing, supervisor and charged
page cache affect the cgroup peak; execution order and cache were not controlled.
The child peak is not total service memory. One run per format is not a sizing,
throughput, cold-start or statistical performance guarantee.

## Security feature observations and limitations

On one invented input, each format returned 1,024 finite unadapted security
features. Before/after provider use, each format's feature vector was identical
(maximum absolute difference zero), supporting context isolation for this
observation. Across formats the maximum absolute difference from F16 was
0.1362131 for Q8 and 0.8169804 for Q4; neither met the 0.002 numerical
comparison threshold. These are differences in one feature vector, not spam or
phishing decisions and not evidence of security accuracy. FDEC-273 separately
observed two Q4 phishing changes from abstention to clear on a different
unlabelled artificial corpus; FDEC-087 previously reported abstention on all
11 positive security examples. These findings, rights, real-mail quality and
release gates remain unresolved.

## Verification

Published source baseline was claim `8ab39a2`. The scoped [assessment](private-scope-assessment-v1.md)
and separate independent model sessions examined the combination, provenance,
isolation and accounting; this was not external legal or organizational review.
The authenticated original manifest and exact source base/adapters, FDEC-267
conversion and GGUF-inspection records, prompt, invented corpus, native probe,
source and linked-library identities were checked before/after each case.
Inputs were copied to sealed anonymous files. Each unit used a 9 GiB cgroup
limit, two CPUs, no swap, private networking, restricted socket families,
protected filesystem and bounded runtime; no memory-max, OOM or OOM-kill event
was recorded. The host controller checked successful loaded/exited systemd
state, status zero and empty cgroups and bound reports and binary records to
terminal proofs. No private output or model bytes were published.

The random F16/Q8/Q4 technical cases, plus an earlier preliminary F16 technical
run under the preceding harness version, completed. The preliminary run is
retained privately and excluded from the three-case comparison. The harness was
strengthened before the measured cases to bind all technical model identities,
the exact probe, successful unit outcomes and current cgroup state. Two negative
isolation checks rejected missing network namespace and missing socket-family
restriction. Synthetic tests passed: preflight gate 6, controller 2, aggregate 2,
partial snapshot 3. Python syntax checks and `git diff --check` passed.

An independent model session wrote and ran a separate root-private recount in
an isolated CPU unit, checked all six terminal proofs, binary record order,
strict-schema/error/repeat counts, model and corpus identities, security
vectors, timing and memory against the aggregate, and returned **PASS**. The
session shares the same VPS and workspace, and independently reran the recount,
not the inference cases. Detailed logs, per-case records and exact protected
identities remain outside Git. Results do not authorize actual mail, model
publication, FDFiles integration or a production configuration.

## LF-normalized script SHA-256

The following files matched the copies used or checked on the VPS:

- `scripts/aggregate.py`: `fdbe0b56270e3d80dbfae0455805e0291266c05e8538c3ae26888f5bbb336008`
- `scripts/common.py`: `d485aa7c0f71526fbd2785023c903205af73f4dabab1c0c0a52c5b65d458de34`
- `scripts/controller.py`: `c8b202265665486a2c691ce6884723a21f2ba863196dbfbf80b6107ba0037d0e`
- `scripts/inspect_technical.py`: `7d59d0bb0a507efd8a01d043f3bb7217ed79e4e449d85828c802487eb496c288`
- `scripts/partial_status.py`: `980b942ad49897469cbb39820cdee0a9c712ac39ccca6f8e9b0d2bf32d52696a`
- `scripts/run_case.py`: `79713841af5872ac4d87ed2ede2a1229e1811a08efb09ff1cdfe8a906c257040`
- `scripts/technical_prepare.py`: `2df15e2eea958d7de6132964ed5f7d88a490d7eb240c9cecebfe1d6941cab482`
- `scripts/test_aggregate.py`: `63b77a51adbae63b363d8a31a989ee0c6139ac3d2fba78bc019ab4311a57168a`
- `scripts/test_controller.py`: `afe40cf9cad288cd0799a6443e21938926fdce7f1da0821b0a4d7592f38e0660`
- `scripts/test_gate.py`: `3732471e1dcf55c8acdbb0267ebfc5bf4099f56623b258ca17d8eb1b8838b1f5`
- `scripts/test_partial_status.py`: `675d2ccd509a3868c90801766396206670bc83c93442f7a9b8fdec0c8980f890`
