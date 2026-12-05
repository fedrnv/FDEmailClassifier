# FDEC-278: guarded baseline and accelerated CPU comparison

Published source base `c7c03ee` on 2026-12-05; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The VPS ran the normal Python selected runtime with only provider 833 selected,
its original F16 weights and authenticated original prompt, a newly constructed
synthetic manifest and public test-only issuer, and two wholly invented inputs.
Other files were verified as required by candidate preparation; their model bytes
were not retained or loaded. The synthetic specialist heads were not executed.
No production guard was changed, and test signatures and test clock are not
real authority. Neither real nor historical mail was used.

The baseline was the content-addressed normal FDEC-276 `native-cpu` release
extension; the AVX2 extension was rebuilt from the same source with
`native-cpu-avx2`. All 73 tracked Cargo, crate and Python source files were
compared against the published source after LF normalization, and both package
wrappers and native extension identities were checked. Baseline native SHA-256
`a6ec6dd9e6266cbe1eb0b0de129601d93715fc7cb39aa898630465df9a626521`;
AVX2 native SHA-256
`f3f0b59fd235840f3af39fa358582ffdaedc329b3d8654d4f44176f70a6330e1`.
CMake caches showed AVX, AVX2, FMA, F16C and BMI2 disabled in the baseline
and enabled in the accelerated build; OpenMP, CPU repacking and AVX-512 were
disabled in both. The accelerated worker checked CPU flags and the existing
FDEC-275 runtime capability guard remained active. Both extensions exposed no
synthetic native exports. The previous FDEC-275 unsupported-CPU emulation is
separate evidence, not proof for every host.

The isolated units used two CPU quota and runtime threads, one role, 2,048
context tokens, one attempt, 300-second request/start limits, 5 GiB memory
maximum, zero swap, at most 128 tasks, private networking, restricted socket
families and no inherited sockets. The code used the ordinary bound API and
strict result parser, including the original model identity and input-span
checks. One baseline case preceded one accelerated case, on an AMD EPYC-Milan
VPS after source identity checks warmed the cache. Request times include bound
submission, validation and result binding, and are one observation per input.
No request response, individual classification fields, emails or weights were
published.

| Observation | Baseline | AVX2 |
| --- | ---: | ---: |
| Artificial request 1 | 98.829 s (schema_valid) | 4.730 s (schema_valid) |
| Artificial request 2 | 98.728 s (schema_valid) | 4.664 s (schema_valid) |
| Candidate preparation | 2.968 s | 2.697 s |
| Runtime startup | 1.074 s | 1.007 s |
| Cgroup peak | 1476.219 MiB | 1476.875 MiB |
| Process peak RSS | 1484.016 MiB | 1484.109 MiB |

baseline: 2/2 schema-valid; 2/2 classified status.

avx2: 2/2 schema-valid; 2/2 classified status.

On these two invented inputs, measured guarded request latency was approximately
21 times lower with AVX2. These are elapsed-time ratios for two single requests,
not per-token performance, a throughput distribution, or a full-service sizing
estimate. Both modes returned schema-valid classified responses, but the test
did not retain or compare the full generated results; it proves neither output
equivalence nor real-mail accuracy. Security classifiers were not run.

## Verification

- AC-01: the separate narrow assessment includes a review by another agent in
  the same shared environment, not an independent organization or legal advice.
  The existing FDEC-276 baseline artifact and new AVX2 build were checked
  against the same source, package identities and native settings; all required
  files and the real prompt were authenticated. The synthetic issuer is not a
  release grant. The initial build command selected the outer Cargo workspace
  and failed immediately; correcting the working directory produced the new
  isolated AVX2 artifact without an unchanged retry.
- AC-02: both separately isolated `cpu_case.py` cases completed, each processing
  exactly two invented requests through the ordinary bound API with strict
  schema validation; no cgroup memory-max, OOM or OOM-kill events occurred.
  The first baseline preflight stopped during candidate preparation because the
  fixture used a file hash where the descriptor requires a canonical prompt
  hash. The fixture was corrected from the independently authenticated
  original description and a new private workspace and units were used; no
  model inference occurred in the failed preflight and no guard was bypassed.
- AC-03: `aggregate.py` independently checked both protected records, matched
  their synthetic input and profile, verified timing and memory fields and
  emitted the table. `verify_inputs.py` rehashed the originals and quantized
  files, original prompt and description, synthetic fixture components and
  artificial inputs after the cases. `verify_builds.py` verified 73 source
  files and both package and CMake configurations. Aggregate SHA-256:
  `030dbb673f74aaab04e523aebc6c7ec89be50c64d792eeee6a93964e2eef0709`.

The VPS CPU feature set, fixed single-run ordering, warmed cache and synthetic
inputs limit generalization. Quantized model guard qualification, security
quality, model rights, real-mail use, release and FDFiles integration remain
separate open work. Private detailed records and failed preflight evidence are
retained on the owner-authorized VPS.

## LF-normalized harness identities

- `aggregate.py`: `e0d4fc1750cc55912b9d3508d0c106192f023002c863651802984681fc63bee8`
- `build_accelerated.sh`: `a261dc0b16521f7f9547092e62a722010b29ddafc9f52a3a3c975e763025bf0d`
- `cpu_case.py`: `e4ebd84783a0ff1ea3d0c66e4b520ab56694487a5b576db866d892a155e48614`
- `prepare_fixture.py`: `2ffd61f92081a4c950bbdf8bfbbabfcd79c034b45eb5a58d97ef8e19bafaf9a6`
- `setup_packages.py`: `f1b3fefd49a2f1e96f4e80015120c0241bef38ad69239263d37b3737ad72718c`
- `source-identities.json`: `21cfa2397758c73ccc7675143e6bf675b2ef9f1466569aafe09b1f8e4fc41d68`
- `verify_builds.py`: `63909cb43d3d35817e15a09a172000e497ed796257ccfe7f3d8e6f312bce38d1`
- `verify_inputs.py`: `33cc4ddddb8ae287479b1ad08183855489d8c3bbcffda5b267b7130749980ba3`
