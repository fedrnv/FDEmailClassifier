# FDEC-302 selected Q8 adaptive-context comparison

## Scope and method

The owner prioritizes model optimization before integration and excludes pruning
and CUDA. This private CPU diagnostic used the selected shared Q8 base, both
authenticated adapters, the security encoder, original prompts and calibration.
It compared fixed 1280 and 2048 contexts on the same 24 invented short inputs,
and adaptive 1280-to-2048 against fixed 2048 on the same invented long input.
All selected cases used the same private diagnostic binary, two CPU threads,
512-token physical microbatch and one generation attempt. The long input was
excluded from both short-only memory measurements.

No real or historical mail, training, weights distribution, production
service, FDFiles integration or release was involved. The independently
reviewed [scope assessment](private-scope-assessment-v1.md) is not legal
advice or authorization for real-mail use. Test grants and observations do not
establish current rights. Prior Q8 decision changes and the security limitations
below remain open.

The private source overlay logged test-only route, phase, native guard and
decode metadata; the separately built normal library did not contain the new
diagnostic markers. The random technical fixture exercised native generation
and nine adaptive boundary tests before selected inference. The default-build
control rejected the selected tuple before tokenizer guard and decode; it had
already loaded model material, so it is not evidence of denial before loading.
The same input had a positive native guard and decode control in the private
build. Test scripts and their independent parser are pinned by published code
identities; individual outputs and selected model identities remain private.

## Observations

| Observation, one sequential run per mode | Fixed 1280 | Fixed 2048 |
| --- | ---: | ---: |
| Child process peak RSS, MiB | 1,385.7 | 1,638.1 |
| Unit cgroup peak, MiB | 1,439.6 | 1,692.8 |
| Median of 24 request times, seconds | 10.850 | 10.794 |
| Worker startup, seconds | 0.937 | 0.997 |
| Complete strict-schema results | 24/24 | 24/24 |

The short-only child peak was 15.4% lower in this one paired measurement; the
context change alone is not proven to cause a repeatable saving. Cgroup peaks
also include verification and charged filesystem cache, whose state was not
controlled. Results are not a production capacity estimate, and the latency
difference is not a performance conclusion. Startup excludes snapshot
preparation; run order and cache state also limit comparisons. No memory maximum, OOM or
OOM-kill event was observed.

All 24 paired short results matched in full, including both general provider
routes and all security fields. This is not a general equivalence or accuracy
claim. Spam and phishing were each unknown on 16 of 24 examples; malware was
unknown on all 24. No positive security classification was observed, so these
tests do not establish protection or readiness for real mail.

For the single long input, the adaptive trace recorded an exact context error,
release and opening of the larger context, full retry and restoration to the
small context. Opening the larger context took 981 ms and restoration 860 ms.
The adaptive and fixed-large classifications matched in full on this one
input. Adaptive and fixed-large child peak RSS were respectively 2,342.4 and
2,330.3 MiB; median request times, each based on one request, were 27.624 and
25.483 seconds. Worker startup times were 0.920 and 1.021 seconds. This single
case does not establish a general latency or memory overhead.

## Verification

Each protected prepare, build, technical, deny, short and long case, and
aggregate ran sequentially in a separate private unit with a 9 GiB memory
limit, no swap, at most two CPUs, 128 tasks, core dumps disabled, private
networking and a bounded runtime. Each completed stage has a protected terminal
proof. The aggregate checked the source, prior lineage, guard, build, corpus,
native paths, role and phase traces, output schema, result pairing and resource
events before and after the cases. Private source, per-case results and logs
remain on the VPS.

Local `test_guard.py`, `test_overlay.py` and `test_aggregate.py` passed the
bounded allowlist, overlay and phase-aware recount checks. The scope review and
pre-launch diagnostic review were independent read-only agent reviews. A
separate agent independently recounted the results in an isolated CPU unit:
it verified the source archive and tree, pinned parser, code manifest,
terminal and output bindings, route, guard, decode, retry, restoration,
security transitions and resource summaries. The recount agreed with the
aggregate. It did not independently rehash every protected weight or prior
document; that provenance continues to rely on the earlier verification chain.
The agent shares the workspace and VPS, and its recount does not establish
rights or qualify the model for production. The agent also compared the
controller separately. Its exact executed [recount script](../scripts/independent_recount.py)
was recovered from the systemd journal, and is tied to this protected run and
unit. The successful terminal state was observed before stopping the unit;
no separate terminal proof file was created for the recount.
