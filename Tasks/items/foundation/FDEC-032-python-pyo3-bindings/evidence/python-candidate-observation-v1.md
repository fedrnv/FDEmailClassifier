# Python retained-candidate preliminary observations

Published execution base `03583671526012f0c336c427013c9711d7c68698`;
developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Only synthetic cache bytes, signed documents and public test keys were used.
Native 5.6 execute admission passed with the accompanying accepted readiness.

The Python binding prepares one retained language-bound candidate using
explicitly supplied manifest, cache and preliminary signed-use inputs. A
read-only, non-constructible observation copies the verified fields and holds
the same Rust candidate via `Arc`. The loaded native extension permits one
registry at a time; the permit remains held by observations, and caller-selected
snapshot budgets are capped at 8 GiB. Input sizes and types are checked before
copying; prepared files are read with the GIL released. The limit covers neither
other extension copies/processes nor total RSS. A caller must supply a trusted
local cache path; path syntax cannot rule out remote mounts or mapped drives.

## Verification

- Windows CPython 3.13, Rust/Cargo 1.98 and maturin 1.10.2: normal local wheel
  built and installed; `python -B -m unittest discover -s bindings/python/tests
  -v` passed 16 tests and skipped four (three test-only fixtures and POSIX
  fork). This run preceded the added pickle and v1-grant assertions. The
  affected lifetime and grant-recheck tests passed separately after those
  additions. The first lifetime rerun failed because a test loop variable
  retained the observation; deleting that test reference fixed the test and
  the affected test passed. The implementation did not change for that fix.
- Linux on the authorized VPS: an isolated CPython 3.13.5 environment and
  Rust 1.98 built the same source with `cargo build --locked --manifest-path
  bindings/python/Cargo.toml`. Five `test_candidate.py` cases passed, including
  an isolated quiescent-fork child that checked PID rejection and exited via
  `_exit`. That full run preceded the pickle and v1-grant assertions; each
  affected test subsequently passed separately on Linux. Matching raw SHA-256
  values were checked for the Rust binding source and final test source on both
  machines. The temporary Linux development checkout is retained for audit.
- A separate Linux Python 3.14 `abi3` forward-compatibility attempt failed to
  compile: pinned PyO3 0.23.5 does not expose the used `PyString::to_str` in that
  mode. It was not retried unchanged. This is not a Python 3.14 qualification;
  the normal CPython 3.13 build above used a different, supported configuration.
- `cargo test --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python`: PASS, three tests. The first Clippy run failed solely on the
  explicit Python trust boundary having nine arguments; a scoped lint allowance
  was added, then `cargo clippy --locked --manifest-path bindings/python/Cargo.toml
  --target-dir target/python --all-targets -- -D warnings`, formatting and
  `git diff --check` passed.
- A separate agent reviewed the design and candidate without executing tests.
  Its findings on local-path assumptions, bounded Unicode conversion, exact
  dictionary keys, valid alternate-grant control, partial-load cleanup, fork
  testing and multiple native-library copies were addressed and re-reviewed.

Git blobs: `bindings/python/src/candidate.rs`
`0da9fcdaed664eaf895fb6c18df5127d867cd0b1`; `src/lib.rs`
`ad3a3cfd1243e459a943e7eede0af83b8baaac32`; `tests/test_candidate.py`
`82531fc8e4a53428979be77ecb32693d6f7f7e0c`; `python/fdemailclassifier/__init__.py`
`f5e733e1c1f79ec1e7252dde69029e103b5e84cc`; `python/fdemailclassifier/_native.pyi`
`947269db0a493400b22fb487f0317ce8042544c1`; `bindings/python/README.md`
`bfeffa693a6ff466e53792e4e0e832a84d925f43`. The local development wheel SHA-256
is `8f6a7d63c8d911ef6985ab769b5b909fb56201c9c4ea60975ad7f5b7707ef81e`.

This is not model admission, trusted authority, proof of rights or freshness,
cross-process memory control, a publication fence, or inference. Fork during an
active operation remains unsupported; the isolated test does not qualify it.
No trained weights, real mail, CUDA, live activation or release was used.
Actual model size and the hard budget have not been qualified together.
FDEC-032 closure, D003 and FDS-2006/2008 remain open. Previously rejected cleanup
targets were not touched.
