# FDEC-314 capped long case and comparison

After the short case was reconciled, a separate isolated unit ran the retained
invented long case once with the same selected Q5 base, two adapters, prompts,
heads, calibration, guard, diagnostic binary and adaptive 1280-to-2048 context
as FDEC-313. It used the full three-role profile, F16 K/V, flash attention,
512-token physical microbatch, two CPU threads, 3 GiB memory maximum, zero
swap and the same network, socket, core-dump and runtime restrictions as the
short case. The limited unit checked protected inputs and binary before and
after inference. No real mail, CUDA, pruning or global cache drop was used.

The systemd unit exited successfully and was reconciled. The retained accounting
reported a completed full native path. A separate reviewer checked the bound
gate, case, baseline and terminal proofs and reprocessed the retained traces
with the existing hash-pinned FDEC-313 parser: the three role cache openings,
adaptive retry and context restoration were present. This reused parser is not
an independently implemented trace parser. Individual long output, its
equality and security details remain only in the protected record.

| Observation | 3 GiB case | FDEC-313 baseline |
| --- | ---: | ---: |
| Child peak RSS | 2,204,594,176 B | 2,204,676,096 B |
| Whole cgroup peak | 3,221,225,472 B | 6,802,599,936 B |
| Child elapsed | 31.148 s | 31.553 s |

The last worker snapshot before exit recorded 17,035 `max`, zero `oom` and
zero `oom_kill` events, and 255,877 microseconds each for `some` and `full`
pressure totals. At that snapshot anonymous, file and shared memory were
32,980,992 B, 3,183,939,584 B and 0 B respectively. These categories are
kernel accounting fields and must not be added as independent totals. The
cgroup reached its limit; the counter indicates reclaim, not by itself an OOM.
The snapshot precedes worker exit and is not a final post-exit counter;
systemd separately reported successful completion. The peak includes source
verification and file cache, not just worker RSS.

The three FDEC-314 units were stopped and their intents cleared after
reconciliation; their cgroups were absent or empty. The private evidence and
original FDEC-313 evidence were retained. No selected case was repeated.

The capped case ran on a roughly 15 GiB host, not a 3 or 4 GiB host. One short
corpus and one long input under distinct cache conditions do not establish
typical speed, real-mail accuracy, security effectiveness, concurrent capacity
or safe FDFiles deployment. Previous Q4/Q8 security drift and the lack of
positive security decisions in the small sample remain unresolved.

The code candidate was published at `b5ef5c5`; the 15 focused synthetic tests
passed locally on Windows and with the pinned Python on the Linux VPS, and
`bash -n budget-entry.sh` passed on Windows. The Linux test-path setup failures
and preflight are recorded in [controller-review-v1.md](controller-review-v1.md).
The exact VPS entry used the published script, with its source and manifest
verified, as follows for each mode in the order `preflight`, `short`, `long`:

```sh
bash /root/fdec314-q5-three-gib-20261207/budget-entry.sh start MODE \
  c4f9617d34e01bc58f32e0fd24d4f7c231dada23171748c5c942ca7fb5591864 \
  2337f40303c7e8ca57ab4329ca56a2f624d2a518368ff902369244335272901b
bash /root/fdec314-q5-three-gib-20261207/budget-entry.sh finish MODE \
  c4f9617d34e01bc58f32e0fd24d4f7c231dada23171748c5c942ca7fb5591864 \
  2337f40303c7e8ca57ab4329ca56a2f624d2a518368ff902369244335272901b
```

The identifiers above bind public test-controller code, not model files or
private inputs. `finish` was run only after the corresponding unit completed.
