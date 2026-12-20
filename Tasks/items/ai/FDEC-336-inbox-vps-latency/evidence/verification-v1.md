# FDEC-336 verification and gate handoff

The implementation is published at
`713d0b82925dd45c8cda2a1e37925cfbd6838c08`, tree
`19b30efe78c59c3ddf5516ba289e89a6a339906a`. The claim was
`7bc7e6172ab6c9a3f6a496c855f8b36388bbc069`. The exact staged tree passed
the normal repository validator with the owned claim current and D015 Active.

## Installed SDK and live VPS measurement

The run used the existing VPS `87.106.11.14` with Ubuntu 26.04.1,
Linux 7.0.0-42-generic x86-64, CPU 7, and an isolated standard CPython 3.13.5
release wheel. It started one worker with a queue capacity of one, a
two-second worker deadline, and a three-second startup limit.

The stopwatch starts immediately before the local SDK request. It includes
SDK input handling, normalization, learned inference, waiting for the
worker, exact request and current authority binding, serialization, decoding
and result validation. The timer stops after those operations return a
usable classification. The 52 fixed independent invented messages cover 12
topics and unclear content in English and Russian. There are 24 HTML
inputs and 12 longer inputs. Combined UTF-8 input lengths range from 40 to
15,537 bytes.

| Scope | Count | Arithmetic mean | Maximum |
| --- | ---: | ---: | ---: |
| Warm, sequential and individually classified | 52 | 0.612428 ms | 1.196875 ms |
| Separate 16 KiB supported-boundary smoke | 2 | 1.054628 ms | 1.263139 ms |

All 52 normal samples produced usable results. The 48 expected topic
results and four expected abstentions matched. There were zero failures,
timeouts or dropped samples. Candidate preparation and worker startup took
0.649347 ms. The first request afterward took 0.481042 ms and was one of
three disjoint warmup messages. The separate 16,384-byte inputs returned
Finance in 0.846116 ms for plain text and 1.263139 ms for HTML.

The fitted 21,208-byte artifact SHA-256 is
`9863595899980a8018507c5f153b09bb16f2aa99615b04fb53ddebec32740ed3`.
The corpus SHA-256 is
`bec4e910855592dd2a70ed0cedfeb78affcc438b8b572a5877507cf731539826`.
Original contributed training and corpus inputs are synthetic. The test
issuer and installation were scoped to the isolated process. Scope covered
VPS staging and SDK testing only. Real-mail quality and production
performance remain unmeasured.

[Accepted per-sample record](vps-samples-v1.json),
[initial per-sample record](vps-samples-initial-v1.json), and
[separate size-boundary record](vps-16-kib-smoke-v1.json).

## Compatibility and controls

- The accepted `--verify` run passed exact artifact hash, grant purpose,
  malformed signed weights, candidate capacity, HTML binding, wrong exact
  request, cancellation, revocation and rollback rejection.
- The standard installed Linux wheel passed the compact SDK test and the
  directly affected host and binding suites. There were 14 passes, six
  feature or fixture skips and 21 passing subtests.
- The separate diagnostic wheel used `--features native-cpu,synthetic-fixtures`
  and pinned llama.cpp `29b52d398b294509746ec0a3f28948a3107c0213`.
  `python -B -m pytest -q -p no:cacheprovider bindings/python/tests/test_topics_runtime.py`
  passed all three retained-provider cases with technical GGUF SHA-256
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.
  In a fresh process, the same pytest command with
  `test_host_runtime.py test_bound_result.py test_binding.py` under
  `bindings/python/tests/` yielded 24 passes, 49 passing subtests and
  three additional native-fixture skips. The selected suite used
  `FDEC_EXPECT_SYNTHETIC=1`. No protected model was loaded.
- On Windows, `cargo test --locked -p fdemailclassifier-core models::selected::`
  had 36 passes and three authenticated-input skips.
  `cargo test --locked -p fdemailclassifier-core runtime::selected::tests --lib`
  had 18 passes and one authenticated-fixture skip.
  `cargo test --locked -p fdemailclassifier-ffi boundary::tests`
  passed all three ABI boundary tests. The locked binding check and both
  Rust format checks passed.
- The initial VPS run measured all 52 samples with both limits satisfied
  and failed its control harness when it attempted to open a second
  candidate concurrently. The final control asserts the existing capacity
  denial. The diagnostic combined pytest process initially crossed an
  asynchronous worker teardown boundary. Fresh retained and selected test
  processes resolved that harness assumption. The measured corpus and learned
  weights retained the same digests in both VPS executions.
- Final newline cleanup changed source text hashes after execution for
  `fit.py`, `corpus.py`, `run.py` and the compact Python test. Their ASTs
  were compared before and after the cleanup and matched. Native and SDK
  runtime code and the measured model and corpus identities are unchanged
  by that formatting change.

## Exact wheel and clean gate setup

The tested release wheel SHA-256 is
`608218187057414bf23b31be9076c9c935fd2227ee27867eaa93d2ae6e9cba03`.
Its loaded native extension SHA-256 is
`91fd7d3cf0ca2787a53cffb8834e57921c8ab1cd733c720f02693fb7792c540d`.
The wheel has been retained and rehashed in the ignored local artifact
directory `local/evidence/fdec336/<wheel-sha256>/` as
`fdemailclassifier-0.0.0-cp313-cp313-linux_x86_64.whl`.
The VPS-owned staging path `/root/fdec336-vps-7bc7e61` and its disposable
builds, test environments and signing inputs were removed. The host
published neither an external service nor a model package.

The gate can use the frozen published source and exact local wheel in a
fresh owned VPS directory. Install the wheel with
`python -I -m pip install --no-deps --no-index <exact-wheel>`, then from the
frozen source tree run
`taskset -c 7 python -B benchmarks/inbox-topics/run.py --workdir <fresh-owned-run> --verify`.
Recheck the native extension, model and corpus digests and retain all samples.

For build reproducibility, the release wheel used Rust 1.98.0
`88d9e12ae178fab0fb5cc050a94da85685d449ea`, Cargo 1.98.0
`797e8a9bc`, maturin 1.10.2 and CPython 3.13.5. The build used
`cargo vendor --offline --locked --manifest-path bindings/python/Cargo.toml`
and an offline Cargo source replacement pointing to the vetted transfer.
The vendor archive SHA-256 was
`b62975d9a5acd03538a94f2119a3feb660a45703e2e01c679d166bce51698692`.
The Linux source archive SHA-256 was
`b07e2cea690c03956ad0d0dc0efa104f3c4e37f9465fa26b71231a585bd335f4`.
The corrected harness-only transfer was
`a324d1e031a6f75b7517ff9e7d68837663f84b77dd10f3efa3fc143b9f6ed466`.
The locked release command was
`maturin build --offline --locked --release --manifest-path bindings/python/Cargo.toml --compatibility off --interpreter <cpython-3.13> --out <owned-wheels>`,
with one compile job per assigned CPU, two assigned CPUs, and default features.
The isolated ordinary and diagnostic wheels were installed and used separately.
