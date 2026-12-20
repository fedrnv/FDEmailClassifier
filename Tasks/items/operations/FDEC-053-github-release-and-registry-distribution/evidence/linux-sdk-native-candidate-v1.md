# FDEC-053 native Linux Rust SDK verification

The retained Linux x86_64 Rust SDK archive was assembled from published commit
7ba446f9413e59d9560e8093b244c29957d00eab, tree
5d5e2b6c83ed9a71e1811235705e933f33a22d7b. The pre-resumption main base was
cd631cc96cc12382c7c69bb1535601f7fa46a744. The exact published manual resumption
was c5d1bc88cb125f387cc7d0c4dc742abcfd23878c. The tested SDK source came from
the retained archive.

## Inputs and host

- Archive SHA-256 `65abec809ed4970dd709c9f8719a8da403e48fd758b07ddfbf51f25b9c6fb091`.
  The archive and receipt remain at the location recorded in
  [the archive evidence](linux-sdk-local-candidate-v1.md). The outer digest and
  `sha256sum --strict --quiet -c SHA256SUMS` passed before each completed build.
- WSL 2 Ubuntu 24.04 x86_64, kernel 6.18.58.1, glibc 2.39, GCC/G++ 13.3.0
  and CMake 3.28.3. Native rustc 1.98.0 identified commit
  `88d9e12ae178fab0fb5cc050a94da85685d449ea` and LLVM 22.1.8. Native Cargo
  1.98.0 identified commit `797e8a9bca276c1c9f9f738d2a20f484fa4eea9d`.
  Both reported host `x86_64-unknown-linux-gnu`.
- Canonical Rust distribution manifest SHA-256
  `3f7d139b73bbbd0004ef6e58b430831c68cdad2b1f64ee2eb35d54c09199489a`.
  The native rustc, rust-std and Cargo archives matched its `xz_hash` entries.
  The toolchain was installed inside the private scratch image. All 103
  vendored registry archives matched the archive's Cargo.lock checksums.
  Cargo used the local vendor directory with `--offline`, and the SDK smoke
  executables and Cargo commands ran in a separate network namespace.
- The FDTasks 5.13 policy SHA-256 is
  `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
  The repository rules SHA-256 is
  `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

## Default-feature workspace

`cargo build --locked --offline --target x86_64-unknown-linux-gnu --jobs 3 --workspace`
built core, FFI, server and the Rust example in the Cargo development profile.
The packaged SDK v1 example executed as a dynamically linked Linux x86-64 ELF
and accepted the synthetic input and bounded configuration. Its SHA-256 was
`4a46a98e36ed9e1b29f94cfaecb0088791ec1e9de5146fd23d7dba5738a17645`.
Core reported three existing dead-code warnings.

## Portable llama.cpp CPU build

The scratch checkout of llama.cpp matched clean commit
`29b52d398b294509746ec0a3f28948a3107c0213` and Git tree
`0fb4d6c434aedd950deb66e93b4d0606875b74ac`. Its MIT license SHA-256 matched
`94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d`.
The SDK crate's build script verifies checkout identity and contents and
builds the native static libraries with its CMake Release recipe. The
feature-enabled Rust build used the Cargo development profile and enabled
only `llama-cpp`.

The standalone consumer resolved its lockfile in a self-contained Cargo workspace
against only the verified vendored inputs. Its path dependency was the
packaged `crates/core`. `cargo build --locked --offline --target
x86_64-unknown-linux-gnu --jobs 3` built it in 13m00s. The x86-64 ELF ran
offline and checked synthetic subject and body handling, input limits and SDK
settings. `nm --defined-only` found `fdec_model_open` and
`llama_model_load_from_file`. The loader path was linked, and the smoke did
not call it or open a model. The executable SHA-256 was
`7fb4babc3e13f42c88e4f05c09657429567bb348ef3d49f73349abf6ccf0f472`.

CMake cache flags showed Release, with native CPU tuning, AVX2, Vulkan,
CUDA, OpenMP and shared LoRA off. The observed C++ objects used
`-march=x86-64 -mtune=generic`. Host `ldd` resolved all dependent libraries.
The consumer's highest recorded versioned ELF imports from
`readelf --wide --version-info` were GLIBC_2.38, GLIBCXX_3.4.29, CXXABI_1.3.13
and GCC_4.2.0. Execution was verified on the stated Ubuntu 24.04 host.

`cargo build --locked --offline --target x86_64-unknown-linux-gnu --jobs 3
-p fdemailclassifier-ffi --features llama-cpp` built and linked a native
`libfdemailclassifier_ffi.so` in 7m35s. This Cargo package context performed
its own CMake build. The ELF shared object resolved its dependencies, and
`ctypes.CDLL` loaded it offline and returned `1` from
`fdec_v1_abi_version()`. The shared object's SHA-256 was
`dacef6bd38b58d6ce5ca6210ab374af2b84ee19fa7c85497d16fb1ade5b26330`.

## Recovery, retained evidence and cleanup

- The initial direct DrvFS extraction was interrupted before any compile after
  reaching 148 files in about 114 seconds. Its Python cleanup completed.
  A scoped ext4 loop write probe passed and cleaned up. Subsequent build
  files lived in ext4 images backed by regular files in project-local scratch
  and mounted in private WSL mount namespaces.
- The first loop-backed run passed the default workspace build and smoke. The
  separate consumer's lockfile step failed because Cargo discovered the outer
  checkout workspace. The disposable fixture received a self-contained
  `[workspace]` table. The corrected run reused the default PASS evidence and
  exercised the portable feature. The initial detached Windows checkout also
  triggered a historical evidence identity validation error through CRLF
  conversion. Verified Git blob materialization corrected that checkout and
  the exact readiness candidate passed the catalog validator.
- Under ignored `local/evidence/FDEC-053/sha256/<sha256>/`, retained and
  read back these execution journals and reproducer inputs.

| File | SHA-256 |
| --- | --- |
| Direct DrvFS interruption journal, `native-sdk-journal.log` | `64d61c2b8f6b6ae543381d9fc1a6fb8ba4b97e4be77f5c9cbd30cf54f073b5e3` |
| Default build and first consumer lockfile journal, `native-sdk-journal.log` | `2458608bd24029c3b4be1da28028d1cd0e5068329cff99c828cb4bf574dda88d` |
| Corrected portable consumer and ABI journal, `native-sdk-journal.log` | `aaedb8c9243f177498c3aa001a9c50a8c03f7a326c9e3f15509199512cbcf023` |
| Default verification driver, `fdec053-native-ext4.py` | `6c5d5e0195196cceaa9172743c38f6ef6d3ae5f173f7e75f57d60fd1e30a837d` |
| Portable verification driver, `fdec053-native-ext4-linked.py` | `6014e67237bed1cfc4db60ce92561febbb2f46860c067ee5f5b8f4995818b98e` |
| Standalone synthetic SDK fixture, `consumer-source.rs` | `dba80c95562b1d2b770e17bbbf7377988f5e262076708efac466d85b1c80b83b` |

Both loop-backed build scopes unmounted and reported successful cleanup.
The Windows-side scratch check confirmed the owned probe, direct extraction
and both ext4 build scopes were absent. The reusable SDK handoff remains the
source archive. The compiled development outputs were removed with scratch.
The detached publication checkout was reserved until exact remote readback.

## Blocker

FDEC-053 retains the published production version, signed and cleared assets,
artifact-specific compatibility and license decisions, reviewed target and
credential readiness, D008 integration and independent review, release
acceptance, and explicit operator authority gates described in
[the prior checkpoint](linux-sdk-local-candidate-v1.md). The FDEC-052 route
retains its own live gates. This checkpoint covers actual model-free local SDK
verification. It carries no Done event or version request.
