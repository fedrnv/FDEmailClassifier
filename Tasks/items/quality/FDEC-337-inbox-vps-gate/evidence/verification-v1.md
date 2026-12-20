# FDEC-337 VPS Inbox integration gate

## Frozen candidate and setup

The published gate candidate and exclusive claim are
`6f5c6f388099bb0dd1fa871e8303841d41355058`, tree
`5449e407d8d3cd7997d0c9d063291aaf8302b472`. The installed wheel and
benchmark source are from the FDEC-336 implementation
`713d0b82925dd45c8cda2a1e37925cfbd6838c08`, tree
`19b30efe78c59c3ddf5516ba289e89a6a339906a`. Git's diff between these
commits contains only append-only FDEC-336 closure and FDEC-337 claim
records. The implementation and executed benchmark bytes are identical.

The authorized VPS used Ubuntu 26.04.1 LTS, Linux 7.0.0-42-generic x86-64,
glibc 2.43 and the verified existing standard CPython 3.13.5 base
interpreter. OpenSSH used the existing pinned host key and unattended
key authentication with strict checking. The gate created a fresh private
stage with permissions 0700. It verified the source archive and wheel
before installing into a private virtual environment. The loaded native
extension resolved under that environment and independently matched
the expected binary hash.

| Input | SHA-256 |
| --- | --- |
| Frozen benchmark and fitter tar | `aa8563faf8810c9d37b8bf2b922c4f97c618da587d6f62639548cf1bc3470ed6` |
| Exact release wheel | `608218187057414bf23b31be9076c9c935fd2227ee27867eaa93d2ae6e9cba03` |
| Loaded native module | `91fd7d3cf0ca2787a53cffb8834e57921c8ab1cd733c720f02693fb7792c540d` |
| Fitted 21,208-byte model | `9863595899980a8018507c5f153b09bb16f2aa99615b04fb53ddebec32740ed3` |
| Frozen 52-message corpus | `bec4e910855592dd2a70ed0cedfeb78affcc438b8b572a5877507cf731539826` |

Reproduction commands from the fresh VPS stage use the exact wheel and
archive sourced by `git archive` from the implementation revision, with only
`benchmarks/inbox-topics` and `training/inbox-topics` in the archive.

```bash
base_python=/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13
"$base_python" -I -m venv "$stage/venv"
python="$stage/venv/bin/python"
"$python" -I -m pip --disable-pip-version-check install --no-deps --no-index "$wheel"
cd "$stage/source"
env -u PYTHONPATH TMPDIR="$stage/tmp" taskset -c 7 "$python" -B \
    benchmarks/inbox-topics/run.py --workdir "$stage/run" --verify
```

## AC-01 passes

The frozen benchmark submitted each message individually and sequentially
through the installed host SDK, with one worker, queue capacity one, a
two-second worker deadline, and a three-second startup limit. Measurement
starts before SDK request handling and includes normalization, learned
inference, waiting, binding the exact request and current authority,
serialization, decoding, and validation of the returned version-1 envelope.

All 52 outcomes matched the corresponding FDEC-336 record by sample ID,
expected outcome and returned classification. The 48 classifications cover
all 12 expected categories with four matches each. Four messages abstained
as expected. There were zero failures, timeouts, drops or excluded samples.
The corpus has 24 HTML entries and 12 longer entries. Combined UTF-8 input
sizes are 40 to 15,537 bytes.

| Scope | Count | Arithmetic mean | Maximum |
| --- | ---: | ---: | ---: |
| Warm, sequential | 52 | 0.587815 ms | 1.097287 ms |
| Acceptance limits | 52 | 60 ms | 150 ms |

Candidate preparation and start took 0.654185 ms. The disjoint warmup
requests took 0.477315 ms, 0.483166 ms and 0.432530 ms. The first is the
first request after startup. All durations in [the run record](vps-samples-v1.json)
are raw nanoseconds. The gate independently recalculated the arithmetic
mean and maximum and checked every duration.

## AC-02 passes

The frozen benchmark's exact installed SDK controls passed wrong artifact,
wrong purpose, signed malformed model, second-candidate capacity, incorrect
HTML mode, wrong request, cancellation and signed authority revocation.
Revoked authority fenced both previously bound serialization and new work.

The separate FDFiles software fixture used committed source
`3bf7c117f5814585e883a77ad8b6d57fa7218c89`, with only `src`, `tests` and
`pyproject.toml` in its archive, SHA-256
`11a50d90ef782b318d7200f1666a0213a036d649a17bf863e7c11ea72e4a7fa7`.
The measured SDK environment stayed intact. The fixture dependencies were
installed under a separate owned directory with no cache or global install.
The package versions and download digests are recorded in the gate result.

Two exact committed FDFiles tests passed with Python unittest in 3.178 s.
They cover authenticated category unavailability with ordinary Inbox HTTP
200, and refusal to commit stale queue leases after message, processing
authority or model changes.

```text
tests.test_fdec_category_api.CategoryUnavailableTests.test_authentication_validation_and_ordinary_inbox_remain_available
tests.test_fdec_mail_queue.FdecQueueTests.test_mutation_revocation_and_model_change_fence_leases
```

The [populated Inbox fixture](inbox_fence_gate.py) passed in 2.358 s with
the same installed SDK and CPU 7. It seeded one synthetic message from
the frozen corpus into a disposable FDFiles store. A bad model was rejected
and the ordinary Inbox returned the seeded message while the categories
route returned `503 classification_unavailable`. The fixture then admitted
the exact legitimate model and bound the expected result to that message.
A newly signed revoked status blocked SDK serialization and new work.
After the mailbox processing grant was disabled, the actual FDFiles queue
rejected the previously captured lease, the database contained zero
classification rows, and the same populated Inbox was still available
with categories unavailable.

For these tests, run from the FDFiles extracted source with `PYTHONPATH`
containing the extracted FDFiles source root, `src`, the isolated dependency
directory and the frozen SDK benchmark directory. Set `TMPDIR` to the
owned stage directory. Invoke the two exact test names with
`python -B -m unittest -v`, and the fixture with
`taskset -c 7 python -B inbox_fence_gate.py`.

The first SSH command for the benchmark failed during shell parsing
before executing any of its shell statements. Transferring an LF shell file
resolved Windows argument quoting. The benchmark ran once and exited 0.
The committed FDFiles tests first stopped at import because the clean SDK
environment lacked fixture dependencies. Both then passed with the separate
dependency directory. The first custom fixture passed the SDK string
directly to the FDFiles bytes API and triggered contract rejection.
The fixture now uses UTF-8 encoding at that boundary, and imports the
account helper by module to keep unittest discovery scoped. No candidate
product bytes changed during any correction.

## Scope and cleanup

The tested authority was synthetic and ephemeral, with filesystem checks
confirming no signer or temporary fixture files remained. The owner-scoped
VPS stage `/root/fdec337-vps-6f5c6f3` was removed, with absence read back.
The exact original local wheel is retained for FDEC-338. Local work used a
fresh detached LF checkout with per-command `core.autocrlf=false`.
FDEC-093's immutable closure proof rehashed to its published digest
`f7a1b32d4038885f1e57fc014782a4b37a57b12e8a6e36152bdd09083eaa940f`.

The Inbox fixture exercises committed FDFiles queue and WSGI boundaries
directly with the installed SDK. Live FDFiles compact candidate activation,
the current FDFiles tip, real mail quality, production authority, resource
contention and production rollout are outside this gate. No production
service, FDFiles checkout or GitHub hosted run was used. Independent
acceptance is the separate FDEC-338 task.
