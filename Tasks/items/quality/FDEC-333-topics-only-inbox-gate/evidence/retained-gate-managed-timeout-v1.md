# FDEC-333 retained Inbox gate checkpoint

The managed Inbox gate is blocked at the request deadline. The exact retained
model admitted and started in the Windows native CPU session. The managed route
with the SDK default two threads reached the 300-second request limit during
the short invented invoice test. No advisory result was published for that
request. The direct four-thread SDK diagnostic classified that same fixture
within the limit. The current managed host configuration cannot select four
threads.

## Frozen inputs and execution

- FDEmailClassifier execution source 1280a525de23d9fa35ef7953b81c88084797f949 (tree 4211fb6ff7818e9bc90bea5b79d3e29c37656d77).
  The locked offline optimized Windows x64 native CPU build used
  cargo build --locked --offline --release --manifest-path bindings/python/Cargo.toml --features native-cpu,
  Rust 1.98.0, Cargo 1.98.0, CMake 3.31.6-msvc6, CPython 3.13.17 and pinned
  llama.cpp 29b52d398b294509746ec0a3f28948a3107c0213. Cargo completed in 8m17s.
  The isolated SDK used the tracked Python package and compiled native extension.
  Loaded extension SHA-256 c5832f62b88e428462bdd00384cfe19114eec19159a3262f4ade5b548f4d0f62.
- FDFiles source 837a003c63505f2c1e356f8d03eaf7f40d7a63d4 (tree 58f171c4c3769949b8172ce1b02c250fdd914141).
  A separately owned export verified 1,843 files against their Git blobs.
  The classification schema SHA-256 was
  049add9a257a8fc5f9da370c3d61108434354c294205f025f4e06aab9577cf46.
  The shared FDFiles checkout advanced before the first launch, so the
  immutable export was substituted as the checkout location before any model
  execution and verified against the originally pinned source.
- FDTasks 5.13 policy SHA-256 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
  and repository rules SHA-256 d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8.
- FDS-2264 protected operator handoff fds2264-local-v1 independently verified
  pinned issuer, installation, status digest and revision floor. The current
  signed status expires 2026-12-28T14:50:55Z. The exact manifest SHA-256 is
  92e47a4997ef095f97dc8844df3d33e70149e5aa0ec27ddf380bf93128d324e1. The only two cached payloads were the retained
  model (SHA-256 7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734,
  1,198,182,240 bytes) and evaluated prompt (raw SHA-256
  09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c, 3,821 bytes).
  Its canonical evaluated prompt SHA-256 was
  656b249a8300dae15b8e7cfcfbd744b7e91dc4314644a73a2674b86f3267533a.
  [FDS-2264 verification](https://github.com/fedrnv/FDFiles/blob/837a003c63505f2c1e356f8d03eaf7f40d7a63d4/Tasks/items/email/fds-2264-retained-833-admission-handoff/evidence/20261226T145333Z-verification.json)
- All execution used invented mail in an isolated local CPU process. The
  disposable managed configuration provided 3 GiB for the Windows verified
  in-memory snapshot and its equal protected disk reservation. The original
  signed authority, cache and staging inputs were used.

## Observations

| Scenario | Bounded outcome |
| --- | --- |
| Managed v4 retained route, request 120 s and lease 180 s | Native TopicsSession started. Delivery failed before a verified advisory result. The driver did not isolate the failing assertion. |
| Managed v4 retained route, request 270 s and lease 330 s | Native start and dispatch submission took 12.404 s. Managed dispatch returned failed. |
| Managed v4 retained route, request 300 s and lease 360 s | Native start and dispatch submission took 10.827 s. The actual SDK TopicsBoundRequest.wait raised its request timeout. Managed dispatch returned failed with no saved advisory result. |
| Expired authority at managed startup | The isolated clock reached the signed expiration, classifier startup failed closed, ordinary Inbox still listed the invented message, and neither classifier result nor authority row was saved. |
| Exact model absent with current authority | A fresh managed process reached the real SDK preparation call and received candidate verification unavailable. Ordinary Inbox still listed the invented message, classifier categories were unavailable, and neither result nor authority row was saved. A same-process attempt after native teardown did not satisfy the stricter SDK rejection assertion and is retained in the third log. |
| Direct SDK diagnostic, 4 threads, 2,048 context tokens, request 300 s | The exact same short invented fixture, manifest, native extension and scoped authority produced a strict, request-bound topic-only v1 classified result with work and finance. Start including admission took 10.302 s. Submit, wait, bind and decode took 205.181 s. Priority and all security fields remained unknown and the suggestion was review. This run exercised the SDK directly, outside the managed Inbox acceptance path. |

AC-01 is unmet on the unchanged managed source. AC-02 is partial. Expired and
unavailable admission preserved Inbox access and left the affected messages
unclassified. A successful managed result is still required to exercise the
original-request, revision and final publication fences on this exact gate
candidate. The labels from the direct diagnostic are observations on one
invented fixture.

The published FDFiles v4 route only forwards staging and timeout options to
the SDK. The SDK's supported threads keyword defaults to two in that route.
The FDFiles host and SDK both cap a request at 300 seconds. Windows does not
support the repository's AVX2 feature. The documented small CPU microbatch
option lowers a memory bound, with no speed gain in the published selected
F16 comparison. Q8 KV is experimental and qualified on Linux only. The
four-thread observation supports investigating a narrow, separately accepted
FDFiles change to pass the SDK setting through the managed route.

Resume on a published managed v4 route that exposes a supported thread setting
meeting the request ceiling for this candidate, or on an independently
authorized faster local receiver. Revalidate exact source, protected handoff,
current signed status and revision floor. Repeat the managed positive and
request, revision and authority final publication fences and safe fallback.
Pass those scenarios before the dependent independent FDEC-334 review.

## Local review material and cleanup

The retained local drivers called the immutable FDFiles and SDK paths.
The managed driver forwarded the original native wait to report its timeout.
The local fixture databases, fresh-process missing-model cache, disposable
runtime configurations and duplicate source archive were removed. Both native
processes released their protected staging, which is empty. The frozen source
export, isolated SDK and these hash-bound local records are held for review.

| Local evidence | Raw SHA-256 |
| --- | --- |
| build.log | 5e5b9dd873f92e971e1d3853c4dd3df3c09038e7a83f7ee862352f57958fe77f |
| gate-attempt-01.log | 05554be78fa7da5d47da492e6d3dd9ded83c2b63ed412ffb06cf761f868f3cbf |
| gate-attempt-02.log | 0d23749df807f27360925928168fa0ff9c2be66520941d10dfcbded742582632 |
| gate-attempt-03.log | e697716b0c0bc95e5d0d0e6ae8f0d8cfc70457b936813e41615d77e9b6d3956d |
| exact_gate.py | 99a1b1d996022bdb177bd694fd8f2d29368c37fba98b52933fed5dfc64cc75fa |
| direct-threads.log | 4dd4506f30eda6ddfa16a34498a0aecf93cb4af0142ceb2a0b7d0142933c203b |
| direct_threads.py | 0c7512978370fee5fdf597b56870da2a15a47846b26d147623db75641a954c61 |
| missing-model.log | 249e72da9f51f5a89b8f9c519c06774e5830b085ffa4697298b4bdc9ef83e19a |
| missing_model.py | 7e3dd9b9c07d281ce20c0657ccbdc838ee905c3024cec555987d5e5c4313327f |
