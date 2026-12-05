# Stock Qwen CPU encoder parity

Published task execution base: `913a7ab`. Local Ubuntu 24.04 WSL, CPU only;
two fixed artificial JSON inputs, no trained classifier providers, specialist
heads, calibration, dataset rows, real mail or credentials. The public stock
[Qwen3-0.6B base license](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/LICENSE)
is Apache-2.0. This test is not a license decision for the selected trained
bundle or permission to redistribute weights.

The stock snapshot was verified using `training/baseline/local_model.py`'s
`verify_snapshot` against the pinned profile before and after each calculation.
Its safetensors SHA-256 is
`f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b`.
The authenticated selected base GGUF SHA-256 is
`6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e`;
the diagnostic checked it before and after both phases. Each run used only
these owner-protected local snapshots, which were not changed or published.

## Result

PyTorch computed the last-128-token mean of final hidden states and RMS
normalization. A locally compiled diagnostic called the repository's exact
CPU `fdec_model_security_features` shim. The tokenizer IDs matched exactly:
10 and 159 tokens respectively. All 1024 features were finite on each side.

| Synthetic input | Maximum absolute error | Mean absolute error | Components above 0.02 |
| --- | ---: | ---: | ---: |
| Short | 0.0018048315454102237 | 0.00030733937539616777 | 0 |
| Long | 0.002941132331542917 | 0.0003954695888307588 | 0 |

The predeclared 0.02 absolute threshold is an exploratory screen, not an
established tolerance for classification decisions. The long input exercises
the 128-token pooling boundary. This does not compare the Mac MLX runtime,
the complete Rust/Python classifier or the trained heads and does not qualify
quality, consent, model admission or the real FDFiles integration.

## Reproduction and safeguards

`training/scripts/stock_encoder_parity.py reference` and `compare` use the
two fixed cases only. The first phase verified the stock and GGUF identities,
loaded the stock model with `local_files_only=True`, `trust_remote_code=False`,
CPU float32 and one PyTorch thread, and wrote the reference under the
owner-only WSL directory outside Git, mode 0600. The second phase was run in
an otherwise empty environment with CPU execution and passed the independently
recorded reference and executable SHA-256 values below; it verified both
before and after. The native diagnostic accepts only case indices `0` and `1`.
An invalid reference digest was rejected before native inference; a nonexistent
stock path was rejected without creating a reference file.

The WSL commands below use the following exact paths:

```sh
P=/root/fdec087-receiver-20261130
S=/mnt/c/GitHub/FDEmailClassifier/training/scripts/stock_encoder_parity.py
G=$P/gguf-probe-selected-20261130/base/base-f16.gguf
R=$P/stock-encoder-parity-20261205/reference.json
N=$P/stock-encoder-parity-20261205/stock-encoder-parity-native
timeout 900 /usr/bin/time -v env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  $P/runtime314/bin/python -B $S reference --stock $P/stock-input/qwen-stock-v1 --gguf $G --reference $R
timeout 900 /usr/bin/time -v env -i PATH=/usr/bin:/bin HOME=/root CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  $P/runtime314/bin/python -B $S compare --stock $P/stock-input/qwen-stock-v1 --gguf $G --reference $R \
  --reference-sha256 ad9049c8f9126e6385ea43f9777cc7bb8eb92d5322f26ee93db4bc051a7363cd \
  --native $N --native-sha256 e4bcf4306d60c9b0bd8ff8307204bf8ff4921faa987fe53ea7a19b1891494a29
```

The native child has a 300-second timeout and a bounded output file. Reference
elapsed time was 5:52, peak RSS 4,892,776 KiB; comparison elapsed time was
1:44, peak RSS 1,992,756 KiB. No CUDA check or GPU inference was performed.

- Python diagnostic SHA-256: `386495b6cbe794f075c02ed4a8d40be521ed15d1b6f1806a0570a2b09e1c203e`.
- C++ diagnostic SHA-256: `76c4e61ebc8959767fe05d74b1896dea9701478b24a307372d08af5f489c9d65`.
- Exact repository `shim.cpp` SHA-256: `d254d02c6b480425eda0def9f2e397dce8f5866b0bcc2d1de11425d9bbf188e5`.
- Compiled native executable SHA-256: `e4bcf4306d60c9b0bd8ff8307204bf8ff4921faa987fe53ea7a19b1891494a29`.
- Private reference SHA-256: `ad9049c8f9126e6385ea43f9777cc7bb8eb92d5322f26ee93db4bc051a7363cd`.
- Pinned clean llama.cpp source commit: `29b52d398b294509746ec0a3f28948a3107c0213`.
  The repository's native CMake project was built with GCC 13.3.0 and CMake
  3.28.3; its CUDA, Vulkan and Metal options were disabled. Static shim and
  llama/ggml archives were linked into the diagnostic. System libc, libm,
  libgcc and libstdc++ shared-library hashes were checked unchanged before and
  after; the local OS and owner-controlled files remain a trust boundary.

The first reference preflight failed before model loading because the existing
`LocalQwen` loader requires the literal distribution version `2.15.0` while
the installed CPU wheel reports `2.15.0+cpu`. This diagnostic was corrected to
accept the exact CPU suffix and verify CPU execution; the changed diagnostic
then produced the result above. The ordinary `LocalQwen` loader is not fixed
by this task. The first standalone link command was rejected by PowerShell's
argument parser and succeeded after quoting the linker group arguments. The
native build emitted upstream deprecation warnings; the build completed.

Independent review checked the two source files, exact input construction,
formula, identity checks and privacy boundaries; it did not run the models.
The reference and build outputs remain in the owner-only WSL evidence directory
and no full vector, weight or email was added to Git. Pre/post hashes do not
protect against an adversarial same-user file replacement between checks.
