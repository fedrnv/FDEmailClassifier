# FDEC-305 selected CPU cache comparison

## Scope and controls

On 2026-12-06 the authorized Linux CPU VPS ran a private, isolated comparison
of the same selected Q8 weight base, two adapters, prompts, security heads and
profile 7. Both test builds used fixed 2,048-token context, two CPU threads,
the 512-token physical microbatch and one generation attempt. Each of four
separate processes handled either 24 newly invented short inputs or one newly
invented long input, with F16 K/V cache or the FDEC-304 opt-in Q8 K/V cache.
No real or historical mail was used. Synthetic signed test grants do not grant
production use. The selected weights, private tuple identities, individual
inputs, outputs and vectors remain outside git.

All three contexts in each selected run reported the requested F16 or Q8 K/V
type and physical microbatch 512. The context reported Flash Attention enabled
in **both** variants: the baseline's automatic setting selected it too. This
observes the context setting, not execution of an individual graph kernel;
the experiment does not isolate a causal contribution of each change.

The protected source archive was based on published commit `ea682c6` and the
private diagnostic scripts are published in this task. Source, retained model
lineage, guard and invented corpus were rechecked around each stage. The first
preparation attempt failed before extraction or inference and was reconciled in
`preparation-attempt-v1.md`; the corrected v2 run is separate.

Technical preflight on random models and synthetic adapters passed for both
cache configurations: the two general roles reached their guards and native
decodes, and a separate bound security test passed. The unqualified Q8-feature
build loaded contexts but rejected the selected private tuple before
tokenization and decode. The ordinary Q8-feature library contained neither
diagnostic markers nor the selected private identities. Resource isolation was
9 GiB memory maximum, zero swap, two CPUs maximum, 128 tasks, private network,
restricted sockets and no core dumps. No stage reported an OOM, memory-limit
event, timeout or unrun input.

## Observations

| Observation | F16 K/V | Q8 K/V |
| --- | ---: | ---: |
| Short inputs: valid results | 24/24 | 24/24 |
| Short inputs: median request time | 10.855 s | 15.429 s |
| Short inputs: process peak RSS | 1,638.31 MiB | 1,331.49 MiB |
| Short inputs: cgroup peak | 1,692.85 MiB | 1,386.64 MiB |
| Long input: process peak RSS | 2,330.70 MiB | 2,023.29 MiB |
| Long input: request time | 25.023 s | 44.159 s |

On the short inputs, Q8 K/V reduced the observed process peak by 306.82 MiB
(18.73%) and increased median request time by 42.13%. Both general roles and
the security role completed on every short input; there were no fallbacks or
request errors. Of the 24 paired complete results, 23 matched exactly; the
topic field differed for one pair. Status, priority and suggested action
matched for all pairs. The three security decisions matched across the cache
variants for all 24 pairs. The long pair matched in the complete result.

Matching security decisions are not evidence of detection quality: malware
was `unknown` on all 24 short inputs, and both spam and phishing were `unknown`
on 16 and `clear` on eight; no head returned `flagged`. The earlier FDEC-280
Q8 `unknown`-to-`clear` difference, the separate FDEC-273 Q4 phishing
abstention-to-`clear` findings, and FDEC-087 abstention on all 11 positive
security cases remain unresolved. Neither this small invented corpus nor one
run per configuration proves accuracy, current rights or service capacity.
RSS and cgroup measurements include allocator, process and page-cache effects;
the long result is a single sample. Keep Q8 K/V opt-in and disabled by default
pending application-specific quality, latency and security evaluation.

## Verification

- Local `test_overlay.py`, `test_guard.py` and `test_aggregate.py` passed,
  including rejection of missing, duplicate, malformed and incompatible cache
  observations and incomplete technical provider traces.
- The VPS stages `prepare`, `build`, `technical-baseline`, `technical`,
  `deny`, `baseline-short`, `q8-short`, `baseline-long`, `q8-long` and
  `aggregate` completed and produced linked private terminal evidence.
- Independent agent `/root/integration_gap_review` executed the separately
  published `independent_recount.py` under the same isolation limits. It
  returned **PASS**, exited successfully, and independently recounted build and
  provenance links, all cases, three cache contexts, guards, decode traces,
  output pairs, security transitions and resources. The unit and its private
  terminal evidence were retained; no additional inference was performed.

AC-01 is supported by scope assessment, provenance, both technical preflights,
default denial and actual cache observations. AC-02 is supported by the four
bounded selected-model runs and complete trace/resource accounting. AC-03 is
supported by the independent recount and the limitations above. This task does
not admit a model, authorize real mail, integrate FDFiles or release software.
