# FDEC-267: isolated base-encoder CLI comparison

On 2026-12-05, the authorized project VPS ran the exact original base encoder
and its Q8_0 and Q4_K_M candidates once each with the same wholly invented
subject/body JSON. Each used a separate bounded CPU unit and the pinned
`llama-embedding` tool. All three returned a finite 1,024-element vector,
passed their model identity checks before and after, exited zero and reported
no OOM or swap use.

| Format | Wall seconds | CLI peak RSS, KiB | Cosine vs F16 | Relative L2 vs F16 |
| --- | ---: | ---: | ---: | ---: |
| F16 | 0.769 | 1,918,708 | reference | reference |
| Q8_0 | 0.718 | 1,230,564 | 0.99945918 | 0.03289127 |
| Q4_K_M | 0.768 | 1,126,392 | 0.98163236 | 0.19098304 |

The vector comparison is calculated from this one synthetic input, with
values rounded to seven decimal places by the CLI. Cosine is the dot product
divided by both L2 norms; relative L2 is the norm of the difference divided by
the F16 norm. The vectors remain in root-only storage outside Git. These
figures are observations, not qualified thresholds or evidence that security
decisions are equivalent. In this example the Q4 vector differs more from F16
than Q8; the practical effect is unknown.

This CLI used mean pooling and its own special-token behavior, while the actual
SDK security path tokenizes differently, takes a mean of up to the last 128
tokens and applies RMS normalization. Thus this is **not** a measurement of
the SDK security features, trained specialist heads, calibration, or actual
spam/phishing decisions. Those require separate, appropriately authorized
checks before a quantized encoder can be admitted to the selected runtime.

The source and launcher are `encoder_compare_v1.py` and
`launch_encoder_compare_v1.sh`. Before execution, they and the pinned shared
helper were independently reviewed and their copies on the VPS hash-matched
the checked-in files. Each unit used a 4 GiB cap, zero swap, two CPUs, a
64-task cap, private networking, restricted socket families, a strict filesystem
and one task-owned writable directory. Identical settings were used for all
three variants. Pinned project libraries were verified; system libraries and
the host administrator remain in the trust boundary.

Peak RSS is for each standalone CLI process, not the combined SDK, protected
snapshots or FDFiles. File-cache attribution and the uncontrolled run order
prevent interpreting cgroup peaks as a complete service memory budget. The
three timings are single observations, not a performance distribution. This
diagnostic does not establish accuracy, authority for real mail, release or
distribution permission.
