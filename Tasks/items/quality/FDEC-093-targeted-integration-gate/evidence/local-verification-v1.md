# FDEC-093 targeted local integration gate

Frozen published candidate `0d4b1daaf298ca7f733cb77b5231bd395da88c50` and tree `1a32949cda0cc2c76feccd8ac801df3ce0987513`.
Exclusive claim `f4d73730cb108504fca3fec447bf64b58253ec2d`.
The claim-to-candidate diff contains only the FDEC-327 dependency event,
readiness renewal event and readiness evidence. All executed product and
component test bytes were identical across those revisions. The cross-entry
harness was exercised as an acceptance artifact and is byte-bound in the
closure proof. It can be copied to `tests/d011_targeted_gate.py` in a
disposable checkout of the frozen candidate.

The manual FDTasks 5.13 policy is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
The native Epic validator consumes the separate deployed 5.6 policy digest
`ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403`
in the machine-readable gate result. The closure proof binds the accepted
task, effective dependencies, unchanged rules and exact local evidence.

## Source selection, preparation and separate distribution audit

Elevated Windows x64, Windows PowerShell 5.1.26100.33648, Git 2.45.1.windows.1,
pinned CPython 3.14.5 and PyArrow 26.0.1. Local CPU environment packages
were torch 2.15.0, transformers 5.23.0, peft 0.22.0, safetensors 0.8.0 and numpy
2.5.5. Run from the isolated repository root as follows.

```powershell
$python = 'C:/GitHub/FDEmailClassifier/training/outputs/fdec324-stock-converter/venv/Scripts/python.exe'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
& $python -B tests/d011_targeted_gate.py
& $python -B -m unittest discover -s training/datasets -p test_source_registry.py -v
powershell -NoProfile -File training/datasets/test-allowlist.ps1
```

The final targeted harness passed both tests in 435.956 seconds.

- **AC-01 PASS.** The published registry and CLI reported
  `insufficient_data` for their empty admitted source set. Preparation also
  reported `insufficient_data` with deliberately unusable input paths, and an
  audit without a private input set reported `insufficient_data`. Six
  focused registry tests and the scoped legacy allowlist passed, including
  the reviewed specialist seed path, incomplete identity, tampered evidence,
  unknown optional source and separate purpose grants.
- **AC-01 PASS.** The gate reused the D002 Parquet, JSONL and EML software-only
  fixture, split seed 19, signed consent and label review. The real prepare
  CLI admitted the same source identities and signed metadata through normal
  selection and reviewed fallback. The fallback excluded an optional source
  with denied rights and a second eligible source absent from the signed
  inventory. It retained the same train row count and private input
  bindings with a separately identified selection manifest. The distinct
  export audit CLI independently replayed those same signed inputs, matched
  the train row count and source identities, and reported aggregate train
  lineage. An isolated fixture authority supplied the simulated reviews,
  verification clock and HMAC key. The entry points ran their normal
  checks against that authority.
- **AC-02 PASS.** The same fixture rejected an unregistered source, omitted
  decision, explicit training denial, modified artifact identity, and
  modified receipt bearing synthetic sensitive text. The prepare and audit
  error paths returned code 2 with fixed diagnostics and empty stdout.
  The output scan covered synthetic message and prompt tokens, fixture
  location in native, JSON-escaped and slash-normalized forms, fixture key,
  record IDs and per-message hashes. Preparations and audits created no
  additional filesystem artifacts in the fixture. The audit kept both
  commercial inference and public weight distribution blocked and marked
  real email quality unverified.

The initial gate scan matched generic words in the intentionally emitted
reviewed denial reason. A direct registry-planner replay confirmed the
origin. The final harness uses the exact synthetic subject and body values
from admitted receipt replay, the signed prompt value and independently
identified paths, record IDs, content hashes and forged receipt marker.
Its failure diagnostics identify only a token category. The initial test
entry point also discovered an imported component TestCase. The final
entry point executes the two targeted gate tests.

## Stock package and inactive FDUpdate boundary

- **AC-01 PASS.** Ubuntu 24.04 WSL x86_64 verified the retained Q5 sidecar,
  exact archive digest and its 534,023,348-byte length. The frozen
  `scripts/package/stock-model.sh` unpack command verified five decoded
  files and recovered the 551,378,272-byte stock GGUF. The pinned CPU
  completion binary, isolated in a network namespace, loaded GGUF V3 and
  reported Q5_K Medium, 311 tensors, 28 layers and 1,024 embeddings.
- **AC-02 PASS.** The same unpack entry point refused the exact archive
  with an incorrect expected digest. It also refused a 536,870,913-byte
  sparse fixture at the FDUpdate size boundary. Neither rejection created
  its output directory.
- **AC-01 and AC-02 PASS.** The actual inactive stager and its frozen
  invocation template passed `docs/release/fdupdate/Test-StageRelease.ps1`
  with a locally held pinned publisher and synthetic SDK/model files.
  The fixture exercised the independent model approval and rights checks,
  exact commit/manifest/workflow identity, wrong artifact length and hash,
  oversized input, and missing operator and prerequisite approval. Negative
  cases left no staged artifacts. The active workflow directory was absent.

The Q5 technical check used the retained exact sibling archive and SHA-256
sidecar in `/root/.fdec324-recovery.tBiZBz8E/qualified/a/`. Reproduction
commands from the WSL verification use an owned private temporary directory.

```bash
repo=/mnt/c/GitHub/fdec093-gate
area=$(mktemp -d /root/.fdec093-stock.XXXXXXXX)
trap 'rm -rf -- "$area"' EXIT
archive=/root/.fdec324-recovery.tBiZBz8E/qualified/a/stock-qwen3-0.6b-q5_k_m.tar.xz
archive_sha=9801b867ecf1a3e11672908c3323b0674ec83c0fe094373ac8e77124d7d6cebb
model=qwen3-0.6b-stock-q5_k_m.gguf
model_sha=9f4fdff1ed341e750c9ff190d9b0c0f6a4352dd09d47df1c5d6822191226a7db
llama=/root/.fdec324-owned/native/bin/llama-completion
[[ "$(stat -c '%s' -- "$archive")" == 534023348 ]]
(cd -- "$(dirname -- "$archive")"; sha256sum --strict -c "$(basename -- "$archive").sha256")
tr -d '\r' < "$repo/scripts/package/stock-model.sh" > "$area/stock-model.sh"
echo "da02e7e95b35174633771f2a7798c3785a1e329f69ae2897306b149fd7aaed61  $area/stock-model.sh" | sha256sum -c
bash "$area/stock-model.sh" --unpack "$archive" "$archive_sha" "$area/unpacked"
(cd -- "$area/unpacked"; sha256sum --strict -c SHA256SUMS)
[[ "$(stat -c '%s' -- "$area/unpacked/$model")" == 551378272 ]]
echo "$model_sha  $area/unpacked/$model" | sha256sum -c
echo "1b06cdfd7f3bd9b0836b87a790be8a8d89782868f0870cb99f69d2b25456ceb3  $llama" | sha256sum -c
unshare --net env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$llama" \
    -m "$area/unpacked/$model" -p '2 + 2 =' -n 2 -c 128 -t 2 -ngl 0 --temp 0 --seed 42 \
    --no-conversation --simple-io --no-display-prompt --no-warmup --ignore-eos --verbose \
    > "$area/probe.out" 2> "$area/probe.log"
# Assert nonzero for both invocations and absence of each requested output.
bash "$area/stock-model.sh" --unpack "$archive" "$(printf '%064d' 0)" "$area/invalid"
truncate -s 536870913 "$area/over-cap.tar.xz"
bash "$area/stock-model.sh" --unpack "$area/over-cap.tar.xz" "$archive_sha" "$area/oversized"
```

FDUpdate publisher bytes came from the local Git blob
`08eb43300c7052902f57b722586ba7e564009e9f:docs/examples/github-actions/fdupdate-publish.py`
in `C:/GitHub/FDUpdate`. The first lookup used an incorrect filename and
stopped before the fixture began. After reading the exact Git tree, the blob
was written byte-for-byte to a private temporary directory, verified as
`b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08`, and
passed to
`powershell -NoProfile -File docs/release/fdupdate/Test-StageRelease.ps1 -CanonicalPublisher <temporary fdupdate-publish.py>`.

## Reused component evidence and scope

The published component evidence is hash-bound in readiness and closure
records. FDEC-090 supplies the independently exercised tiny random CPU
LoRA, optimizer and checkpoint-resume result. FDEC-092 supplies the
additional checkpoint, signed export and distinct rights/quality decision
checks. The later stock documentation did not change those implementation
paths. FDEC-324 supplies the two independent stock Q5 builds and additional
archive negatives. FDEC-327 supplies the two independent stock Q4 builds,
published membership and alternate exact transport. The Q4 archive was
473,668,104 bytes with SHA-256
`190ec259de8258b7b0a5e67bca217ba40675ae0e2e48a31a7f0cbe8600ef89df`,
reconstructing a 484,220,256-byte GGUF with SHA-256
`e4833569e840868690f9be3fb35307eca919f3ca486a9995ea88ef1793bf4ee6`.
The recipe and directly required base model conversion remained identical.
FDEC-325 supplies the previously verified pinned publisher wire-format
integration against its mock transport. The inactive stager positives and
negatives were repeated here without provisioning rights for actual weights.

This evidence covers owned software fixtures and technical stock load.
External corpora, production model training, achieved classification
accuracy, distribution clearance, product model admission and FDUpdate
publication remain outside the verified result. The final gate's own fixture,
the WSL extraction and the FDUpdate staging fixture cleaned up through their
normal owners. The retained archive and offline tools are reusable from
their prior accepted verification. Independent acceptance belongs to
FDEC-094. The first-closure version request is pending the qualified local
allocator.

The two preliminary jobs were interrupted after reaching unintended
duplicate component tests. Process inspection confirmed neither job
remained live. Their small software-only scratch fixtures contain no
reparse points. Host command review rejected the exact reviewed
`Remove-Item -LiteralPath ... -Recurse -Force` action and a narrower
per-entry `Remove-Item -LiteralPath` cleanup as `blocked by policy`.
The four still-owned residual directories are under
`C:/Users/Administrator/AppData/Local/Temp/2` and require administrator
cleanup through an approved path.

| Residual directory | Files | Bytes |
| --- | ---: | ---: |
| `fdec-d002-pipeline-wc1uuiyn` | 61 | 94,517 |
| `fdec-d002-pipeline-lk0j4lxg` | 61 | 94,517 |
| `fdec-export-contract-oym1zj6b` | 15 | 3,347 |
| `fdec-export-contract-8e99wdv2` | 15 | 3,347 |
