# FDEC-294 selected shared Q8 worker: private profile comparison

This diagnostic used the exact selected Q8 base, both authenticated manifest
adapter identities, the original prompt, security heads and calibrations
through the FDEC-293 worker. It used the same 24 invented FDEC-280 inputs,
not real or historical mail. The signed grants and observations were test
fixtures, not current-use authority. The [scope assessment](private-scope-assessment-v1.md)
records the separate review and its limits. Private weights, identities,
individual inputs, outputs and vectors remain on the authorized VPS.

Each of the seven nonempty role combinations ran in a separate CPU process,
with a 2,048-token context, two threads, one request attempt and the full
physical microbatch. In the table, A and B are the two general providers and E
is the base encoder. Every profile returned 24 strict-schema results, with no
request errors, omissions, OOM, OOM-kill or cgroup memory-limit events. The
encoder-only profile intentionally has no general provider and returned 24
abstentions; it is not equivalent to a complete classifier.

| Profile | Native generation calls per request | Snapshot MiB | Preparation s | Startup s | Process peak MiB | Unit peak MiB | Median request s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 1 | 786.8 | 2.926 | 0.793 | 1114.7 | 1147.8 | 5.177 |
| B | 1 | 786.8 | 2.936 | 0.800 | 1114.6 | 1147.9 | 5.161 |
| A + B | 2 | 806.1 | 2.924 | 0.884 | 1413.2 | 1466.4 | 10.363 |
| E | 0 | 767.5 | 2.930 | 0.771 | 1087.9 | 1102.1 | 0.219 |
| A + E | 1 | 786.8 | 2.889 | 0.869 | 1384.1 | 1417.9 | 5.365 |
| B + E | 1 | 786.8 | 2.908 | 0.902 | 1384.0 | 1417.6 | 5.414 |
| A + B + E | 2 | 806.1 | 2.901 | 0.971 | 1682.5 | 1736.9 | 10.565 |

These are single observations on one VPS, with uncontrolled cache warmth.
Snapshot is the registry's retained-byte accounting, process peak is child
peak RSS, and unit peak includes before/after verification and charged file
cache; none is a complete service capacity estimate. Preparation and startup
are distinct measured stages. The native counter records calls entering decode,
not proof that each provider completed or that no fallback occurred. All
observed requests had the stated call counts; per-provider completion and
fallback are not exposed by the classifier result.

All 24 full-profile wire results matched the corresponding FDEC-280 merged-Q8
results, including every security field. The latter had a 2,958.0 MiB unit
peak and 9.422 s median request; this diagnostic observed 1,736.9 MiB and
10.565 s respectively. The observed unit peaks differ by about 41.3% and the
medians by about 12.1%, but the harnesses, charged verification/cache and
individual model layouts differ; these are not controlled capacity or
throughput guarantees. FDEC-287 measured a lower-level shared Q8 path, not
this full classifier, and cannot independently establish matching wire results.

On the eight examples intended to represent phishing, phishing was unknown
eight times; on the eight intended spam examples, spam was unknown eight
times. Malware was unknown on all 24. No positive security assessment was
produced. These intended groups are not independently validated labels and
establish neither accuracy nor protection. FDEC-280 had already observed a
Q8 spam change from unknown to clear versus F16 on one ordinary example;
FDEC-273 separately observed Q4 phishing unknown-to-clear changes. This
diagnostic does not resolve those findings or authorize real-mail processing.

## Verification

| AC | Evidence |
| --- | --- |
| AC-01 | Independent bounded-scope assessment; authenticated lineage, protected inputs, tuple guard, source and corpus rechecked before and after each case. Separate default build rejected all three protected tuples and the control request before native decode. |
| AC-02 | Seven sequential isolated CPU units, each limited to 9 GiB, zero swap, two CPUs, 128 tasks, bounded runtime, private networking and restricted sockets. All 168 requests were accounted for; every unit produced terminal and resource evidence. |
| AC-03 | Protected aggregate revalidated builds, inputs, current outputs, schemas, resource events, terminal proofs and the matched FDEC-280 Q8 baseline. An independent agent's separate wire-contract recount returned PASS in an isolated unit; it recalculated profile counts, resources, medians and every paired security transition. |

The independent review was a separate agent session sharing this workspace
and VPS, not an external organization. It independently counted the retained
records and verified their linked build and terminal proofs; it did not rerun
the model, independently rehash the model weights or establish usage rights.
Its isolated `systemd-run --wait` returned zero and the protected log contained
only PASS; the collected transient unit's later absence is not treated as a
terminal success record.

The first source preparation attempt stopped before inference because its raw
Git archive file had Windows line endings while an earlier source identity used
normalized lines. The files matched after normalization; a controlled resume
revalidated the complete extracted inventory. An initial shell wrapper for the
remaining profiles failed before starting any case; a corrected sequential
wrapper was used without retrying an inference. No case was interrupted or
rerun. Individual logs and the initial failed preparation remain protected.

No CUDA, pruning, actual email, deployment, distribution, FDFiles integration,
production use grant, accuracy assertion or release decision is included.
