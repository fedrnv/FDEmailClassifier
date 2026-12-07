# Python wheels for the shared CPU interface

At published source `f926c20`, local wheels were built and installed in clean
task-owned environments. These are development artifacts, not released wheels
or permission to distribute model files. FDEC-032 remains InProgress under the
owner-approved software overlap.

On Windows CPython 3.13, the already installed maturin 1.10.2 built the
ordinary default wheel offline with `maturin build --offline --locked
--manifest-path bindings/python/Cargo.toml` and the selected local interpreter.
It contained one native extension, the typing marker and stub. Installed with
`pip install --no-index --no-deps`, `python -I -B -m unittest discover -s
bindings/python/tests -v` ran 54 tests successfully, with 23 skips for Linux,
technical weights or test-only features. The ordinary wheel correctly reports
the optional shared backend unavailable. Its SHA-256 is
`d19b248c5cebc11a27a854de3471a816d1f7da8e9888d322f4033a16b7a12205`.

On the authorized Linux CPU VPS, maturin 1.10.2 was downloaded from PyPI into
a task-owned environment and verified against the official release SHA-256
`efcd496a3202ffe0d0489df1f83d08b91399782fb2dd545d5a1e7bf6fd81af39`.
The first offline wheel build failed because `portable-atomic` was missing from
Cargo's metadata cache. The missing locked dependency was fetched into a
separate task-owned registry; subsequent builds ran offline in CPU-bounded,
network-isolated units. The source archive plus changed overlays were checked
against the published code, with no private model data in the build.

Two Linux CPython 3.13 wheels were built with `--compatibility off` for local
verification, installed with `pip install --no-index --no-deps` into distinct
new environments, and tested from the installed paths. Both contained one
native extension, the typing marker and stub; neither exposed synthetic test
factories. Each installed-wheel suite ran 54 tests successfully with 19
expected skips. The first enables `native-cpu-shared-lora` and has SHA-256
`6fdf0a0682ab515ba2f0636da21dbb597bf1c2463b37ff3f03412091a1b70759`.
The second also enables `native-cpu-avx2` and `native-cpu-small-ubatch` and
has SHA-256
`994cdf1c809c1938876f7b10553f4aa12c3703afef3a49bc8c6391612ff8c6a5`.
Its CMake cache recorded shared LoRA, AVX2 and small CPU microbatch enabled,
with Vulkan, Q8 K/V and test counters disabled. This AVX2 wheel requires a
compatible CPU; neither local Linux tag establishes manylinux portability.
The separate random-Q5 technical guard and execution tests are recorded in
[quantized-python-progress-v1.md](quantized-python-progress-v1.md); neither
installed wheel embeds those test guards or trained model weights.

The newly created Windows test environment was verified at the exact resolved
task-owned path before cleanup, with 17,103,312 bytes of files. Automatic
approval review rejected `Remove-Item -Recurse` for that environment with the
stated reason `blocked by policy`. It remains at
`C:/Users/Administrator/AppData/Local/FDEmailClassifier/audit-tools/fdec032-quantized-wheel-20261207/venv`;
no alternate removal was attempted. The tested wheel remains alongside it.
Existing previously denied targets remain untouched.

The installed-wheel checks use synthetic documents and do not establish
selected-model rights, accuracy, security quality, real-mail use, production
capacity or FDFiles integration. The default selected-model guard remains
closed. No CUDA, pruning, actual mail, model redistribution or release occurred.
