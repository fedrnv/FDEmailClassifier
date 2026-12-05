# FDEC-273 private synthetic security comparison

Published source base: `7b6273c`. FDTasks developer policy 5.7 SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`; native task admission remains qualified as 5.6. A separate [scoped assessment](private-diagnostic-assessment-v1.md) and [independent review](independent-review-v1.md) record the operation's limits and unresolved rights. The work used the owner-authorized private Linux VPS, three exact selected/derived base encoders, the two original heads and calibrations, and 16 short artificial ASCII templates assembled from word fragments with private randomness. There were no real messages, historical rows, hosted tests, CUDA, external inference, training, pruning, model publication or deployment.

## Paired observations

The standalone diagnostic linked the same `fdec_model_security_features` implementation used by the native adapter: it tokenizes the canonical subject/body-shaped input, averages the last up-to-128 token features and applies RMS normalization. The artificial corpus is unlabeled and root-private; individual strings, feature vectors and scores remain private. All three variants returned 16 finite vectors of 1,024 values. The reported distances compare each pair against the F16 vector for the corresponding artificial input.

| Encoder | Mean cosine vs F16 | Minimum cosine vs F16 | Mean relative L2 vs F16 | Maximum relative L2 vs F16 |
| --- | ---: | ---: | ---: | ---: |
| F16 | 1.00000000 | 1.00000000 | 0.00000000 | 0.00000000 |
| Q8_0 | 0.99955132 | 0.99947828 | 0.02994066 | 0.03230235 |
| Q4_K_M | 0.97996627 | 0.97748623 | 0.20001549 | 0.21219684 |

The unchanged `SecurityHead::score` and `SecurityCalibration::decide` Rust APIs were applied to those vectors with the selected `und` policies:

| Encoder | Spam clear / flagged / abstained | Spam exact agreement with F16 | Phishing clear / flagged / abstained | Phishing exact agreement with F16 |
| --- | --- | ---: | --- | ---: |
| F16 | 16 / 0 / 0 | 16 / 16 | 12 / 0 / 4 | 16 / 16 |
| Q8_0 | 16 / 0 / 0 | 16 / 16 | 12 / 0 / 4 | 16 / 16 |
| Q4_K_M | 14 / 0 / 2 | 14 / 16 | 14 / 0 / 2 | 14 / 16 |

The two Q4 spam changes were F16 `clear` to Q4 abstention; the two Q4 phishing changes were F16 abstention to Q4 `clear`. Q4 had greater numerical drift on this corpus. These results do not establish which decisions are correct, accuracy on mail, security protection, full SDK behavior or a model-use grant. In particular, the prior FDEC-087 control check reported abstention on all 11 positive security examples; agreement with the baseline cannot resolve that limitation.

## Identity, isolation and direct checks

| AC | Local evidence | Result |
| --- | --- | --- |
| AC-01 | Scoped assessment and separate reviewer; protected FDEC-267 conversion report; original selected head/calibration SHA-256 checks; verified pinned source and static libraries; bounded VPS units | PASS for this narrow diagnostic. A Python supervisor checks the exact role/hash, streams each model to a sealed anonymous file, rehashes the sealed bytes, and passes its descriptor to the probe. A separate synthetic negative test rejects wrong identities and lengths, proves model and corpus sealing against write/truncate and checks descriptor release. The standalone C++ probe has no allowlist of its own: direct invocation outside that supervisor is outside the authorized test. |
| AC-02 | CPU-only F16, Q8 and Q4 units using one root-private generated corpus and the native feature implementation, plus random technical-model preflight | PASS: 16 finite 1,024-dimensional vectors per selected model; no OOM or swap. The low-level probe does **not** call `classifier::security::extract_features` or its production hash/token guard; production guards and code were not changed. |
| AC-03 | Non-shipped Rust scorer validates vector record hashes and exact head/calibration digests, then calls existing security arithmetic; a separate agent independently recomputed vectors, sequential float32 heads and decisions | PASS: aggregate values agree within `1e-12`. Existing original and derivative model files, heads, calibrations and linked native libraries were rehashed after use. |

Each encoder unit was configured with a 5 GiB memory cap, no swap, two CPUs, 64 tasks, private networking and `AF_ALG`-only socket families. Each worker checked its live cgroup memory and swap limits, rejected IPv4, IPv6 and Unix sockets and rejected inherited sockets. All three retained unit-property snapshots were captured while active and confirmed CPU, task, memory and networking settings. One observed run per format is not a throughput or latency benchmark.

The supervisor independently checks the private corpus sidecar against the sealed corpus on each run; the retained root-owned corpus and sidecar both have change times before all three case starts and matched on post-run audit. Individual encoder records do not separately bind that corpus digest. Consequently identical corpus use is strongly supported inside the trusted root/VPS and filesystem-metadata boundary, but is not proven by a per-case cryptographic corpus attestation. The standalone probe itself has no model allowlist and is not authorized outside the verifying supervisor.

An earlier synthetic prototype used templates recoverable from the probe source; it was retained privately and replaced before publishing. The final corpus is generated privately from randomness, retained root-only, and passed via a sealed descriptor; no full corpus strings or corpus digest are published. The earlier prototype scorer compiled and produced an aggregate; clippy reported two constant-size chunking warnings, so the scorer was changed to `as_chunks` and the result recomputed. The prototype's two scorer aggregates were byte-identical; final v2 results are a separate corpus and are the only results tabulated here. The final scorer passed offline release clippy with `-D warnings`. Task-owned private workspaces and intermediates are retained; previously auto-review-denied cleanup targets were not retried.

The source archive SHA-256 was `e0112db0b6ae6c25c9ab9bb345ee7784a39d85c438b52bc28acdfd7656f2dc36`; the final overlay and builder were `b1d98b1587f87ad919f03b04527706c56b834cde21a0e3a9f3fe955760eb1e70` and `1e533479f9ade7a0eeea2e03158135961546a345a637b899b63acf7c6bf0fc95`. The final standalone native binary SHA-256 was `e3af5511c7e4d35633ee0646d2033926e88f1360de7176c4a5a24d12f3011e38`; the linked-library inventory SHA-256 was `d9929aee6d573b9d3656479dc5550d2358667b5c857e12fe00c0dfad977d4135`; final scorer binary SHA-256 was `1e4c607e63886678594adcc7bee69600f7b251e2e605ff9147bad4765c67731c`; aggregate SHA-256 was `d7ef559a9107a9884befad09d46eb8e365d32c018c4dc9768d18f7ff3ff9f64b`. The native library came from the FDEC-272 release CPU build using the verified llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`. The failed prototype clippy and corrected build remain in separate VPS systemd journals; no hosted workflow executed acceptance tests.

## Normalized harness source SHA-256

- `scripts/audit_sources.sh`: `15efcdc07d881fabcc2bac000892c52bce56b382ccc150a08170fc3e3e97f1ce`
- `scripts/generate_corpus.py`: `fd9e44426428cb8605984892c8ba02a5b84335db3b9bc7ed7347abab7b82bb26`
- `scripts/native_feature_probe.cpp`: `98ab441b5d9f1d8c7d8509398040a5de369a29d645f88b0768243f20bde6c67b`
- `scripts/run_encoder.py`: `44571e8e7fdd12528504a0508792b901e48bda8c07f665d629d0468de4cc2f2c`
- `scripts/score/Cargo.lock`: `0793b0d3e51201712a08fa0c89f78464ecb62b4001077dd28f017fb4b8dad433`
- `scripts/score/Cargo.toml`: `9cfaede694c019201e6357c37ff404b4d35015ded71c30016ac1a86c9254647a`
- `scripts/score/src/main.rs`: `9beda6f37399402b44a072cc91931d1ebf180e953ca4ff1e0d2f2793474f33ee`
- `scripts/test_sealed_input.py`: `6c0d56d781c9b43f1171b42187a69acf9aab9da1c58423f9a50f7440df913745`
