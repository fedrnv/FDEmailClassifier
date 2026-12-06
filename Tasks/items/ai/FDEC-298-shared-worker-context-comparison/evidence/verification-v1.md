# FDEC-298 shared Q8 worker context comparison

## Scope and configurations

The owner prioritizes model optimization before FDFiles integration and
excludes pruning and CUDA. On the authorized Linux CPU VPS, this private
diagnostic compared contexts 2048 and 1280 using the selected shared Q8 base,
both authenticated manifest adapters, base encoder, original prompt, security
heads and calibration. Both cases used the same private test executable,
512-token physical microbatch option, two CPU threads, one request attempt,
the same 24 invented short inputs and one invented long input. No weights,
thresholds, accepted product source or existing protected artifacts were
changed. There was no actual or historical email, training, production service,
model distribution, FDFiles work or release. The independent [scope assessment](private-scope-assessment-v1.md)
is engineering review, not legal advice or authorization to use real mail.

The private source copy added test-only route and tokenizer-guard observations
and retained FDEC-297's native diagnostics. It recorded static role, status,
token and context metadata, not text, scores or vectors. The normal library
build excluded the new FDEC-298 diagnostic markers; this private copy still
contained the earlier FDEC-297 native diagnostics and is not a production
artifact. Test-only signed grants and observations are not current-use rights.
The prior 2048-context FDEC-297 results were matched by protected input and
output bindings; its binary differed because this comparison added telemetry.

## Matched outcomes and context boundary

The fresh 2048-token run returned 25/25 strict-schema results. The 1280-token
run returned 24/24 valid short results and one error on the long input. All
24 paired short results, topics, priorities, statuses and actions matched; all
72 paired short spam, phishing and malware decisions matched. Diagnostic
records showed both general providers and the separate security route completed
for each short input in both modes. All 25 fresh 2048 results matched the
retained FDEC-297 2048 results. This does not prove general numerical or
semantic equivalence.

The long input was checked for unchanged prepared text and no truncation.
At 1280, the first provider's guard reported a token count exceeding the
context capacity and the worker returned `ClassificationFailed`; the second
provider and security route did not execute. At 2048, the same input produced
a valid result. This is an explicit error, not a partially checked safe result.
The runtime currently exposes the error generically; its cause must not be
inferred from that error alone outside this diagnostic. A 1280 context is not
an acceptable universal default for long inputs without an independently
designed safe handling path.

On random technical fixtures, the actual native tokenizer/generator accepted
768 tokens plus the 512-token generation reservation and rejected 769 plus
512; it accepted 1280 tokenizer tokens and rejected 1281. A separate synthetic
shared-route test checked both providers, either single-provider fallback,
neither usable and simulated errors in each provider, including whether
security and final recheck ran. The simulated errors are not themselves a
native guard test; the protected long-input trace records the actual guard
overflow. Successful classification alone does not establish that both
providers ran or that security decisions establish safety.

| Observation, one sequential run per mode | Context 2048 | Context 1280 |
| --- | ---: | ---: |
| Child peak RSS, MiB | 2,330.1 | 1,385.4 |
| Unit cgroup peak, MiB | 2,385.9 | 1,458.7 |
| Median of 24 short requests, seconds | 10.948 | 10.930 |
| Valid short results | 24/24 | 24/24 |
| Long input | valid result | guard error before security |

The peak memory figures are observations, not a controlled estimate of
context savings: the 2048 case fully processed the long input while the 1280
case rejected it early. Child RSS can include verification subprocesses;
cgroup peaks include verification and charged filesystem cache, whose state
was not controlled. Neither service capacity nor a stable latency difference
can be concluded. No OOM, OOM-kill or cgroup maximum event was recorded.

On the eight examples intended to represent phishing, phishing was unknown
eight times in each mode; on the eight intended spam examples, spam was
unknown eight times. Malware was unknown on all 24 short cases. Intended groups
are not independently validated labels and no positive security assessment
was produced. The FDEC-280 Q8 spam change and earlier Q4 phishing changes remain
open; this small synthetic comparison does not establish accuracy, protection,
current rights or release readiness.

## Verification and retained attempts

| AC | Local evidence |
| --- | --- |
| AC-01 | Independent bounded-scope review; checked protected source, corpus, manifest/derivative lineage, test-only guard, builds and unchanged inputs. A default build rejected the selected tuples before decoding. The normal private-copy library excluded the new FDEC-298 markers. |
| AC-02 | `controller.py prepare`, `build`, `default`, `baseline` and `small` ran sequentially in isolated units with 9 GiB memory maximum, zero swap, at most two CPUs, 128 tasks, private networking, restricted socket families and bounded runtime. Each completed stage has a protected terminal proof. `aggregate.py` checked the strict result parser, 24 paired short outputs, long guard/route behavior, prior baseline, protected inputs and resource events. |
| AC-03 | A separate agent ran `independent_recount.py` in an isolated unit and returned PASS for the protected result schemas, route/guard evidence, prior baseline, stage proofs and resource summaries. Its private terminal proof and recount are retained. The agent shares this workspace and VPS, did not rerun inference or independently rehash the full model weights, and does not establish rights. |

`python -B Tasks/items/ai/FDEC-298-shared-worker-context-comparison/scripts/test_overlay.py`
passed local syntax, scoped overlay, CRLF, isolation-entrypoint and route-parser
checks. The intentionally interrupted first build and the second build's
hard-link verifier failure, random-model preflight and link-check recovery are
preserved in [build-attempt-v1.md](build-attempt-v1.md) and
[build-attempt-v2.md](build-attempt-v2.md). No failed selected-model inference
was retried. The private v3 source, tests, observations and individual results
remain on the VPS; earlier protected evidence was preserved.
