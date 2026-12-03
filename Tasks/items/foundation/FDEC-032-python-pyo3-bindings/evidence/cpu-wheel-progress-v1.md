# Python CPU-backed wheel preparation

Published resume baseline `f4a37ec`; FDTasks 5.7 policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The Python workspace now exposes the explicit `native-cpu` feature forwarding
to the core's pinned `llama-cpp` feature. The default remains the development
scaffold; a CPU candidate must explicitly enable this feature. This does not
open a model or add any path-based admission bypass.

Windows Server 2025 x86-64, CPython 3.13, maturin 1.10.2, Rust 1.98.0, local
Visual Studio CMake/MSVC and the clean pinned llama.cpp revision
`29b52d398b294509746ec0a3f28948a3107c0213`:

- `cargo tree --locked --manifest-path bindings/python/Cargo.toml --features
  native-cpu -e features -i fdemailclassifier-core`: PASS; the Python feature
  activates the core `llama-cpp` feature.
- With `FDEC_LLAMA_CPP_DIR` set to the pinned checkout and CMake on PATH,
  `maturin build --locked --manifest-path bindings/python/Cargo.toml --features
  native-cpu --target-dir target/python --out target/python/fdec032-cpu-wheel
  --interpreter <local-build-venv>/Scripts/python.exe`: PASS. The local CPython
  3.13 wheel SHA-256 is
  `657ec028a1613aa064963515cce7e38cb2e5a003cfe6271d1d560ce5ebce7439`.
  Generated CMake configuration records CUDA, Vulkan, Metal and dynamic backend
  loading OFF. The wheel is a local development artifact, not a released package.
- Installed the wheel into the existing isolated build venv with pip `--no-deps
  --force-reinstall`, then ran `python -B -m unittest discover -s
  bindings/python/tests -v`: eight passed and the one test-only synthetic-wheel
  scenario was intentionally skipped. The normal wheel exposes neither
  synthetic request nor synthetic self-test; `Classifier()` still rejects a
  missing admitted model. The isolated build venv retains the CPU-feature wheel
  for subsequent local integration work.
- With the same pinned source and the 15,676,512-byte random-weight technical
  GGUF SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`,
  `cargo test --locked -p fdemailclassifier-core --features llama-cpp
  cpu_load_tokenize_and_generate_deterministically_on_technical_model --
  --ignored`: PASS on CPU. This tests the core backend directly, not the Python
  wheel's model-opening path. `git diff --check`: PASS.

Reviewed canonical LF SHA-256:

- `bindings/python/Cargo.toml`: `accee51567b854b5f5c8b07cf0d9a9883c79a6c3da524759c32fb1e546e66ea7`
- `bindings/python/README.md`: `a518fd3354c9403d5ff1c69b87dc8fae2e2f0236795482832e02113ae7a5ccb2`

Python-to-native inference with an admitted selected model remains untested
and unavailable: there is no public trusted bundle-admission bridge. This
checkpoint does not establish actual model authority, quality, real-mail use,
wheel redistribution rights, D005 closure or release. No trained weights, real
mail, CUDA, Mac or network inference was used. Reusable build outputs remain;
previously policy-rejected cleanup targets were not touched.
