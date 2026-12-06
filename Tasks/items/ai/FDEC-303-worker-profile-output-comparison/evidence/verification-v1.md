# FDEC-303 retained worker profile output comparison

## Scope and evidence

The owner prioritizes model optimization before integration and excludes pruning
and CUDA. This private recount reused FDEC-294's protected seven selected Q8
worker profiles on the same 24 invented inputs; it did not run the model again.
Each profile used an isolated process, context 2048, full physical microbatch,
two CPU threads and one generation attempt. A and B denote the general-provider
roles and E the separate security encoder. The [scope assessment](private-scope-assessment-v1.md)
is engineering review, not legal advice or permission for real-mail use.

The recount checked the prior source and corpus verifier, source/archive and
build bindings, exact prior runner, case logs and outputs, terminal records,
role masks, non-stub/test-only flags, decode counts, strict published result
parser, security-role boundaries and saved resource observations. It verified
the protected prior input chain before and after the recount and rechecked
observed files. Terminal and case records are hash-linked but do not have an
independent signature anchoring each record: their authenticity remains within
the trusted root-private VPS and prior FDEC-294 verification boundary. The
recount unit was root-private, network-isolated and resource-limited; individual
inputs, outputs and model identities remain private.

## Matched outcomes

All seven profiles contained 24 strict-schema results. Each partial profile had
24 exact-index pairs against A+B+E; no case was silently omitted. Numbers below
are matches out of 24, not accuracy scores. The measured resources are the
retained FDEC-294 single-run observations, not a new inference benchmark.

| Profile | Full result | Topics as set | Status | Priority | Action | Peak RSS MiB | Unit peak MiB | Median request s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 15 | 24 | 24 | 23 | 20 | 1,114.7 | 1,147.8 | 5.177 |
| B | 9 | 17 | 24 | 24 | 24 | 1,114.6 | 1,147.9 | 5.161 |
| A+B | 16 | 24 | 24 | 24 | 24 | 1,413.2 | 1,466.4 | 10.363 |
| E | 0 | 0 | 0 | 0 | 3 | 1,087.9 | 1,102.1 | 0.219 |
| A+E | 20 | 24 | 24 | 23 | 20 | 1,384.1 | 1,417.9 | 5.365 |
| B+E | 17 | 17 | 24 | 24 | 24 | 1,384.0 | 1,417.6 | 5.414 |
| A+B+E | reference | reference | reference | reference | reference | 1,682.5 | 1,736.9 | 10.565 |

Wire-order topic matches equalled the set matches in this sample. The E-only
profile is an abstaining security-only configuration, not a complete general
classifier. A+B without E returns unknown security fields; it does not provide
the security checks of the full configuration. A+E had about 17.7% lower
observed process peak and 49.2% lower median request time than A+B+E in these
single runs, with four different complete results. This does not prove a
repeatable performance gain or preserve quality beyond these inputs.

For spam and phishing, each profile with E produced the same decisions as the
full profile: 8 clear and 16 unknown per head, with no flagged result. In
profiles without E, those fields were all unknown; eight full-profile clear
results per head became unknown and the other 16 remained unknown. Malware was
unknown for all 24 cases in all profiles; this path does not support a malware
assessment, regardless of E. Unknown and omitted checks do not mean safe.
FDEC-294's native decode counters show calls, not successful completion of each
provider or absence of fallback; the retained data cannot resolve that distinction.

The intended spam and phishing groups are author labels, not independently
validated ground truth. Cache and verification conditions were not controlled;
process RSS and cgroup peaks are not a service capacity guarantee. One observed
Q8 spam unknown-to-clear change against F16 and earlier Q4 phishing changes
remain unresolved. This comparison does not establish accuracy, protection,
current rights, production readiness or real-mail permission.

## Local checks

`python -B Tasks/items/ai/FDEC-303-worker-profile-output-comparison/scripts/test_compare.py`
passed pairing, field order, role omission, wire transitions and invalid
mask/index/group/decode/completion fixtures. The pinned `driver.py start` and
`driver.py finish` ran the protected recount in a single CPU unit with a
9 GiB memory ceiling, zero swap, at most two CPUs, 128 tasks, core dumps
disabled, private networking, restricted socket families and null output
streams. Its protected terminal record binds the aggregate and code.

An independent agent ran [independent_recount.py](../scripts/independent_recount.py)
in a separate isolated CPU unit with the same resource and network limits. It
recomputed the schemas, all paired fields and security transitions, source and
case/terminal bindings and resource summaries; the results matched. The
protected terminal proof and exact script copy remain on the VPS. The reviewer
shares the workspace and host, did not run the model, and relied on the prior
verifier and root-private evidence rather than an externally signed terminal
record. This review does not establish rights or production readiness.
