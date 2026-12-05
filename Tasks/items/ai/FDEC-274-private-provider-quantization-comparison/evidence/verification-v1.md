# FDEC-274 verification: private provider format comparison

On 2026-12-05, six isolated CPU cases used the two exact selected general
providers and their own FDEC-267 F16, Q8_0 and Q4_K_M artifacts. Each used the
same 16 newly generated, randomized, artificial and unlabeled subject/body
inputs. No real messages, historical rows, external inference, GPU, pruning,
production guard changes or public model copies were involved.

All 96 native calls returned success, ended at a native end-of-sequence token
and passed the shipped strict version-1 parser, including cross-field checks.
There were zero unfinished responses, native errors or invalid schemas. Each
comparison below has 16 valid paired responses; topics are compared as sets,
and the whole result is compared as a normalized object including list order.

| Provider | Candidate vs own F16 | Topics | Priority | Action | Status | Whole result |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 833 | Q8 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| 833 | Q4 | 13/16 | 16/16 | 16/16 | 16/16 | 13/16 |
| 1234 | Q8 | 16/16 | 16/16 | 15/16 | 16/16 | 15/16 |
| 1234 | Q4 | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |

Each case verified the exact protected conversion record, original or
derivative model identity, prompt descriptor and sealed model, corpus and
system-prompt descriptors before invoking the unchanged low-level shim. A
protected case report binds the SHA-256 of the sealed corpus and output; all
six match the same retained corpus and their respective result files. Original
and derivative models, descriptor, native libraries and corpus were checked
again after the series. The pinned upstream llama.cpp source verifier checked
all 4,607 tracked files. The private reports, corpus and outputs remain on the
authorized VPS, root-only; neither individual values nor low-entropy digests
are published here.

The initial incomplete generic-backend attempt and the change to the checked
AVX2/FMA/F16C/BMI2, CPU-repacking and OpenMP backend are documented in
`backend-change-v1.md`. The latter backend is not equivalent to the current
generic production build. The new cases used identical backend settings, two
native/OpenMP threads, a 5 GiB cgroup limit, zero swap, private networking,
restricted address families and one model at a time. The supervisor verified
CPU features, exact runtime library hashes and process mappings; systemd also
imposed a 1,900-second unit limit. No case hit the cgroup memory maximum or
reported an OOM event. The verification trusts root and the VPS environment.

For context only, each single case included sealed model preparation plus 16
sequential generations. The observed elapsed seconds and cgroup peak MiB were:

| Provider | F16 seconds / MiB | Q8 seconds / MiB | Q4 seconds / MiB |
| --- | ---: | ---: | ---: |
| 833 | 77.902 / 1476.5 | 75.346 / 944.2 | 66.759 / 919.8 |
| 1234 | 78.364 / 1476.6 | 74.687 / 944.4 | 67.182 / 919.4 |

These are single warmed-cache observations, not per-request latency
distributions, cold-start measurements, a complete service budget or a
controlled comparison with the interrupted generic backend. Sealed memfd and
page-cache accounting affect the cgroup peak.

The random-model preflight, CPU/library and network isolation checks, sealed
input identity and mutation rejection, strict-schema and cross-field rejection,
and source-copy verification passed. `test_controller.py` exercised missing
and corrupt reports after a nominally successful unit and a valid report; both
negative scenarios failed closed. An independently requested agent reviewed
the restricted operation and separately recomputed the protected aggregates;
its session shares the workspace and is not an independent organization.

The direct native probe does not run the full SDK's untrusted-span check,
production hash guard, fallback behavior or security heads. These short
unlabeled synthetic strings establish neither real-mail accuracy nor security
quality; matching an F16 answer does not establish that it is correct. FDEC-273
separately found quantization changes in security-head decisions and the prior
FDEC-087 control records both heads abstaining on all 11 positive cases.
Rights, model origin, real-mail consent, production admission and release
remain open and are not changed by this task.
