# D003 targeted development integration gate

Run from the root of a clean candidate checkout on Windows AMD64 using
CPython 3.13.17 with NumPy 2.4.4 and safetensors 0.7.0 for the direct
interaction and MLX numerical fixtures. The existing FDEC-019 audited CPython
3.14 environment covers the export and guarded data fixtures that require its
pinned PyArrow wheel.
The export lock is `models/export-runtime-requirements-win-py314.txt`.
The existing export bootstrap can prepare the tooling with hash-bound
artifacts and explicit local opt-in.

```powershell
py -3.13 -m venv .venv/d003-fixtures
$D003FixturePython = ".venv/d003-fixtures/Scripts/python.exe"
& $D003FixturePython -m pip install --only-binary=:all: numpy==2.4.4 safetensors==0.7.0
py -3.14 -B training/export/bootstrap.py --opt-in
& $D003FixturePython -B scripts/verification/d003.py --export-python .venv/export/Scripts/python.exe
```

`$D003FixturePython` is the path to the dedicated CPython 3.13 environment.
The gate also uses Cargo's locked offline dependencies to exercise the Rust
calibration consumer. A missing dependency, timeout or failing check produces
a nonzero gate exit. Results are reported per check group.

The gate uses invented prediction data and numerical artifacts. It checks the
strict stock response boundary, trainer and checkpoint contracts, multilingual
metric arithmetic, calibration and Rust abstention vectors, protected MLX
handoff and return, PEFT format and hash integrity, and GGUF packaging and
default-deny rights. It also checks the Q5 budget controls with synthetic
accounting fixtures. The calibration suite intentionally skips its private POSIX
compact-storage case on Windows. The gate's portable test verifies Windows
rejects this path before writing an inventory. The negative cases verify
sanitized rejections and the integrity of prior or producer fixtures. Synthetic results establish software
behavior for those inputs. The gate runs locally without CUDA, Apple
activation, private material, trained-model use, release, or publication.
Use the task's closure evidence for the frozen candidate and any historical
observations carried forward within their original scope.
