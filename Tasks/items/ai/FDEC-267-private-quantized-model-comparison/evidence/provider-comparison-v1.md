# FDEC-267: isolated provider inference comparison

On 2026-12-05, the authorized project VPS ran each original and each Q8_0 and
Q4_K_M candidate of providers 833 and 1234 once, in six separate bounded CPU
units. Inputs were the same authenticated system prompt and one wholly invented
subject and body. There was no mailbox, real message, external inference, GPU,
pruning, or shared concurrent model instance.

| Provider | Format | Wall seconds | CLI peak RSS, KiB | Strict schema valid | Same answer as own F16 |
| --- | --- | ---: | ---: | --- | --- |
| 833 | F16 | 5.084 | 1,506,644 | yes | reference |
| 833 | Q8_0 | 4.883 | 962,512 | yes | yes |
| 833 | Q4_K_M | 4.731 | 935,184 | yes | yes |
| 1234 | F16 | 5.386 | 1,506,524 | yes | reference |
| 1234 | Q8_0 | 5.033 | 962,548 | yes | yes |
| 1234 | Q4_K_M | 4.632 | 935,024 | yes | yes |

Peak RSS is `/usr/bin/time`'s peak for the isolated `llama-completion` child;
its mapped weights may include pages already present in the host cache. The
units' cgroup peaks were approximately 333–335 MiB for F16/Q8 and 541 MiB for
Q4. They include the Python harness and input hashing, but page-cache charges
are affected by which cgroup first loaded a page. They are consequently not
directly comparable with process RSS or a reliable full-service RAM budget.
No unit reported an OOM event or used swap. Timing is a single observation,
not a performance distribution or a cold-cache comparison.

The original and candidate hash, size, pinned CPU tool and project-library
identities were checked before each run, with each model checked afterward.
The same context, batch, thread count, greedy sampling, seed and output limit
were used. For each response the script rejected duplicate keys, accepted only
the CLI's fixed end-of-text marker following the JSON, and checked the strict
v1 result and cross-field rules using the exact hash-checked SDK parser. Answer
comparison used canonical parsed results; generated text and its potentially
guessable hash remain in root-only storage, outside Git. The tool's marker is
not proof of the token-level finish reason.

Source and launcher are `provider_compare_v1.py` and
`launch_provider_compare_v1.sh`. Before the successful `v2` units, a first
unit stopped in 84 ms, before model file access, after detecting a journal
socket inherited through standard output. The changed launcher sends stdout to
`/dev/null` and stderr to a protected file, retaining the socket-denial check.
The updated source and launcher were independently reviewed, committed and
hash-verified on the VPS before rerunning. The six successful units used 4 GiB
memory caps, zero swap, two CPUs, a 64-task cap, private networking, restricted
socket families, a strict filesystem and one task-owned writable directory.

This verifies two component-level outputs for one synthetic message, not
classification quality, numerical equivalence, real-mail use, security-head
behavior or any release authority. It is not a measurement of the combined
SDK, protected snapshots, concurrent requests, other profiles, or FDFiles.
The base encoder and its security heads need their own appropriate checks;
these six runs do not exercise them. Original historical metrics do not
automatically apply to the quantized candidates.
