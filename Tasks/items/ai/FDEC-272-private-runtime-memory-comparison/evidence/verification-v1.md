# FDEC-272 private runtime startup comparison

Published source base: `15e2b9a`. FDTasks developer policy 5.7 SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`; native task admission remains qualified as 5.6. Measurements ran on the owner-authorized Linux VPS with the original selected GGUFs and the separately identified FDEC-267 private Q8_0 and Q4_K_M derivatives. Inputs remained root-private and were checked against the protected FDEC-267 conversion evidence before and after the matrix. No hosted acceptance tests, CUDA, real mail, generated model output, deployment, distribution or pruning were used.

## Result

The unmodified selected CPU runtime started all seven nonempty role subsets in each of the three formats. The harness called no classification or inference; each manifest and signature was constructed solely for the test with a publicly known test key. The prompt, specialist heads and calibration are synthetic. Logical manifest paths still contain `f16` because that is the current schema's fixed role mapping; the format labels below reflect the actual verified files, not those path names. The test did not change production identity guards or establish model admission, real-mail authority, accuracy, specialist behavior, steady-state load or a release grant.

Each case used 64-bit Linux, a separate process, a normal `--release` CPU extension without synthetic exports, 2,048 context tokens, two configured CPU threads, queue capacity one and `shared_model_snapshots=True`. The candidate always retained all three model files, while the runtime loaded only selected roles. Candidate timing covers file streaming, sealing and hashing; native preparation creates shared leases; runtime timing ends when startup returns. Values are one observation per configuration after identity checks warmed the source cache, not latency distributions or cold-start guarantees. Page cache attribution can make process peak RSS and cgroup peak differ materially; the cgroup figure includes the test process and its charged memory and is not the memory footprint of a complete deployed service.

| Format | Roles | Candidate, s | Native preparation, s | Runtime start, s | Peak RSS, MiB | Cgroup peak, MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Q4 | 833+1234+encoder | 1.337 | 0.000 | 1.578 | 2043.2 | 2048.3 |
| Q4 | 833 | 1.341 | 0.000 | 0.527 | 672.5 | 1503.6 |
| Q4 | 1234 | 1.338 | 0.000 | 0.521 | 672.5 | 1504.0 |
| Q4 | encoder | 1.329 | 0.000 | 0.577 | 755.8 | 1503.8 |
| Q4 | 833+1234 | 1.307 | 0.000 | 0.985 | 1317.9 | 1777.5 |
| Q4 | 833+encoder | 1.328 | 0.000 | 1.038 | 1401.4 | 1777.9 |
| Q4 | 1234+encoder | 1.359 | 0.000 | 1.045 | 1401.3 | 1778.1 |
| Q8 | 833+1234+encoder | 2.167 | 0.000 | 2.141 | 2811.7 | 2820.3 |
| Q8 | 833 | 2.112 | 0.000 | 0.680 | 904.0 | 2274.5 |
| Q8 | 1234 | 2.363 | 0.000 | 0.723 | 904.0 | 2274.5 |
| Q8 | encoder | 2.233 | 0.000 | 0.819 | 1061.7 | 2274.9 |
| Q8 | 833+1234 | 2.158 | 0.000 | 1.428 | 1780.9 | 2549.0 |
| Q8 | 833+encoder | 2.161 | 0.000 | 1.428 | 1938.4 | 2549.3 |
| Q8 | 1234+encoder | 2.116 | 0.000 | 1.440 | 1938.3 | 2549.1 |
| F16 | 833+1234+encoder | 4.138 | 0.000 | 3.282 | 4549.3 | 4565.4 |
| F16 | 833 | 3.892 | 0.000 | 1.022 | 1436.9 | 4026.9 |
| F16 | 1234 | 3.992 | 0.000 | 1.034 | 1437.0 | 4017.0 |
| F16 | encoder | 4.005 | 0.000 | 1.216 | 1733.7 | 4017.7 |
| F16 | 833+1234 | 3.995 | 0.000 | 2.119 | 2846.5 | 4292.5 |
| F16 | 833+encoder | 3.963 | 0.000 | 2.309 | 3143.3 | 4293.3 |
| F16 | 1234+encoder | 4.174 | 0.000 | 2.301 | 3143.1 | 4293.3 |

Candidate snapshot budgets: F16 3724.8 MiB, Q8 1987.1 MiB, Q4 1218.5 MiB.

For the full set, compared with F16, measured cgroup peaks were approximately 38.23% lower for Q8 and 55.13% lower for Q4. These are startup observations under this experiment's settings, not accuracy or operating capacity claims. For a one-role F16 case, process RSS was about 1.4 GiB while the cgroup peak was about 3.9 GiB because all three original candidate snapshots remained charged. A smaller RSS alone should therefore not be used to size a server.

## Verification and provenance

| AC | Local evidence | Result |
| --- | --- | --- |
| AC-01 | Normal CPU extension build from source archive and pinned llama.cpp tree; protected input and FDEC-267 evidence hashes verified; synthetic test issuer; bounded units | PASS. The pinned tree verifier checked its tracked files, Git flags and ignored inventory. Every measurement case observed a 9 GiB cgroup memory maximum, zero swap, denied IPv4, IPv6 and Unix sockets, no inherited socket and a private root directory. Units were configured with two CPU quota and 128 tasks; these two properties were not independently sampled inside every case. The extension had no `_synthetic_` exports. |
| AC-02 | Sequential `run_cases.py --measure`, 21 isolated model startup units, preceded by a technical random-weight all-role preflight | PASS: all 21 cases and the preflight completed; each reported zero OOM, OOM-kill and memory-maximum events. No worker invoked classification. |
| AC-03 | Separate `aggregate_results.py` read each worker record, checked it against the controller, scope, profile, timing, budget and memory events, then `prepare_fixtures.py --verify-only` rehashed original and six derivative files | PASS: complete matrix verified and originals and derivatives still match the pre-run identities. The actual protected aggregate JSON remains outside Git. |

Source archive SHA-256 `b05da011e940ba4a45a6f4e97c361e0bf0f56873840a9c98896aeea34786ac19`; release script overlay SHA-256 `96498bb0d822c0a0f3345049d646a076397937a99d8df70fdf0780de175f1232` and later measured-order overlay SHA-256 `ce4a31e5b136fd97ec1b78a02ed915ed47950b55c6b454f7d227923dfcadaf36`. The normal release native extension SHA-256 was `142f60f9cda494ea162a4999709e5f6e97481bee69a62ed024ccb21e3a7f34a9`; pinned llama.cpp revision was `29b52d398b294509746ec0a3f28948a3107c0213`. The protected controller record SHA-256 was `77da15782ba68b00c19dd984e0f177e16e8228bcd7b3532dafec5a0def19fc69`; the independently generated aggregate SHA-256 was `1f8719f4f743bf9a996a2f036030f489f3187f4dbf4fa4eeab5e93dc9793ddf8`. Release build and technical, measurement and audit units were `fdec272-build-release-v1-20261205`, `fdec272-technical-release-20261205`, `fdec272-measure-release-20261205` and `fdec272-audit-release-20261205`.

An initial debug-build experiment completed an F16 one-role startup, with 64.676 seconds spent preparing the candidate; the controller and the next case were stopped after recognizing that unoptimized Rust hashing would distort timing. Its partial records were retained and are not included in the release matrix. The later experiment changed to an optimized release build and a separate workspace and unit names, rather than retrying the same functional candidate. Task-owned private workspaces and hard links are retained; they are not public artifacts. Prior automatic-review-denied cleanup targets were not retried.

## Normalized harness source SHA-256

- `aggregate_results.py`: `447c2c7cfccadca4e2c5b4a0f769b5b39d305d470ab936df249a23f21755b151`
- `prepare_fixtures.py`: `16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7`
- `run_cases.py`: `29d1212b09d87e33581e71439e0a388d0d8073a0f881a2871e5d8264699076a0`
- `startup_case.py`: `8e4e7c02ae25d5c5913a5bbb5369e69e00d85593ffd77970c3f087065597a33e`
