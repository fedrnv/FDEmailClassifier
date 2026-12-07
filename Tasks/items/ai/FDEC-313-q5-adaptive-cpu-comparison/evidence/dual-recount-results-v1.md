# FDEC-313 combined Q5 CPU comparison

## Scope and accounting

On 2026-12-07 five separate, bounded units completed and were reconciled on the
owner-authorized CPU VPS: selected default denial, two matched short cases,
adaptive long and fixed long. The cases used the same selected private Q5_K_M
base, two adapters, prompts, heads, calibration and binary; their 24 short
inputs were the same inventor-created records. The long input was excluded from
both short measurements. All cases checked their protected inputs, diagnostic
source, guard and paired build before and after execution. No historical or
real email was used.

The paired diagnostic build used the root-private source described by
`source-verification-v1.md`: base archive at claim `de0d4bb`, the pinned task
overlay and exactly three diagnostic transformations. The v4 build controller
and v1 case controller were independently pinned and reconciled as documented
in `private-build-v1.md`, `case-controller-synthetic-v1.md` and the retained
private proofs. The dual recount used the code candidate at `eece1dc`, pinned
in `recount-controller-candidate-v2.md`, and its synthetic qualification is in
`recount-controller-synthetic-v2.md`.

All three roles reported cache flags 28: F16 K and V with flash attention
enabled, no Q8 K/V, and a 512-token physical microbatch. The units had two CPU
threads, a 9-GiB limit, no swap, private networking, restricted sockets, core
dumps disabled and bounded runtime. Memory-event counters `max`, `oom` and
`oom_kill` were zero. There was no CUDA or pruning.

## Matched short inputs

| Measure | Adaptive, initial 1280 context | Fixed 2048 context |
| --- | ---: | ---: |
| Observed / expected | 24 / 24 | 24 / 24 |
| Schema-valid / all roles completed | 24 / 24 | 24 / 24 |
| Errors, fallback, unconfirmed traces, missing | 0 each | 0 each |
| Child peak RSS | 1,203,167,232 bytes | 1,467,711,488 bytes |
| Whole cgroup peak | 2,433,159,168 bytes | 2,437,099,520 bytes |
| Child elapsed | 217.174 s | 220.032 s |
| Median request latency | 8.647 s | 8.773 s |
| Snapshot preparation / startup | 9.149 / 0.721 s | 9.190 / 0.797 s |

All 24 validated pairs had structurally equal JSON results, including all
security fields. Both cases were eligible for full-path pairing and the short
traces contained no context retry. The smaller context reduced peak child RSS
by approximately 18.0% in these runs; this is not a throughput or accuracy
claim. Cgroup peaks include the surrounding input verification and file cache,
and must not be interpreted as process RSS or a production service budget.

For spam and phishing, each comparison contained eight clear-to-clear and 16
unknown-to-unknown transitions; malware had 24 unknown-to-unknown transitions.
No positive flagged outcome was observed in this small sample. Equal results do
not establish detection quality, calibrated performance or protection.

## Long input and limitations

The adaptive long child took 31.553 s with 2,204,676,096-byte peak RSS; its
cgroup peaked at 6,802,599,936 bytes. The fixed long child took 26.446 s with
2,193,887,232-byte peak RSS; its cgroup peaked at 5,045,555,200 bytes. The
adaptive reopen and restore were observed at 791 ms and 659 ms respectively.
These single-input figures are not a capacity or latency distribution. The
private trace and checked harness were independently reviewed for the
overflow, release, 2048 retry, 1280 restoration and absence of input
truncation. Individual long outputs, their equality and security outcomes stay
in the root-private proof.

Two independently authored calculations agreed on every primary aggregate.
They share input authentication, strict parser, trace parser and the same
isolated unit. A separate agent reviewed the retained proofs and reran the
existing pinned source verifier against the actual 3024 files and 638
directories; it did not independently implement that verifier or rebuild the
system toolchain. This is independent arithmetic and review within those
boundaries, not independent source/trace implementations or a reproducible
system build. The random Q5 technical fixture's fallback and separate
technical Q5_K observation remain as described in `preflight-checkpoint-v1.md`.

The invented sample, test grants and these measurements do not establish
current production rights, security effectiveness, real-mail accuracy,
concurrent capacity or release readiness. Prior Q8 K/V and Q4 security drift
remain unresolved; their percentages cannot be added to this comparison.
Weights, individual outputs, private identities, inputs, logs and keys remain
off Git.
