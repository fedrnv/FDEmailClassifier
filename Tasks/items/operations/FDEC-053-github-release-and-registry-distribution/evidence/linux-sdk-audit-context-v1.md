# FDEC-053 Linux SDK audit context

The reproducible Linux x86_64 Rust SDK source archive built from published
commit `93dbbe9d360fa11cb92713390ecc991c2fd5d85b` and tree
`05eff02c94ec3fda59e0da58b29c93488ab98526` is 330489 bytes with SHA-256
`97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f`.
The [manual readiness](linux-sdk-audit-context-readiness-v1.json), resumption
and narrow scope amendment were published at
`76a4ecaa88bef562c069a3462987439dc9ee2c89`. The bound FDTasks 5.13 policy is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and the
repository rules hash is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

## Local artifact and reproducibility

Retained under ignored project-local
`local/evidence/FDEC-053/sha256/97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f/`
as `fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz` and
`SHA256SUMS`. The outer receipt SHA-256 is `d731c2cdb2360aba14e178c890b02f851af53a49f0c23d46976167ed55a4bbae`.
Both files were read back from that location.

With WSL Ubuntu 24.04 x86_64, Git 2.43.0, GNU tar 1.35 and gzip 1.12,
used Git's exact producer commit, tree metadata and an object cache limited
to the allowlisted package blobs and producer recipes. Ran
`bash scripts/package/rust-sdk.sh COMMIT OUTPUT.tar.gz` twice with
independent staging and output names in a loop-backed ext4 image under
ignored project-local scratch and a private mount namespace. The exact
published recipe SHA-256 is
`16d719ddd62bf951d43851fb7c9c3c951c4e0b9592073e74c802a25dbc617380`.
Both archive digests and `cmp` matched. Extraction and
`sha256sum --strict --quiet -c SHA256SUMS` passed. The staged-recipe
check passed before committing. The repository validator passed the
staged readiness, scoped correction and final evidence candidates with
223 records. Each commit was read back from the authoritative main ref.

Compared every regular archive member to the prior verified archive and
every tracked member directly to the new producer Git blob. The archive has
213 regular files and 111 directories under a single root. The check covered
case-insensitive path uniqueness, exact directory closure, normalized ownership,
mtime and modes, and the reconstructed 212-entry sorted inner checksum
inventory. The 206 original tracked payloads matched the predecessor bytes.
Exactly four tracked records were added:

| Archive member | SHA-256 |
| --- | --- |
| `docs/api/dependency-audit-fdec036-v1.md` | `ec0de7db8fa079e86cdaa3bb97997838eb386a53fe822eb7dad29afd2c854ec6` |
| `docs/api/dependency-audit-fdec328-v1.md` | `87e2906a0d93d1a1c6cf0b06cd9dc5e3d1dc01ae8311339c56dda677b165ff55` |
| `docs/api/dependency-inventory.json` | `08a20ca81cc0feebd19ec1b556669172c67c83ab833104809a89016980d7e3d0` |
| `docs/legal/cargo-supply-chain-review.md` | `73d1baceba8350c542826d955f8cbd20f0d2f6caed1144259732dd0b1dd6c297` |

The only changed members were the generated README
(`20511a265d2b7804e28d74c7577a5c282e35f894caf97294ee8e47e8b8de5f78`),
checksum inventory
(`ba54bfdb7dff3c3fc5caed0ae3fe33ad319069e09f87c01e05a064116a1e5328`),
and `BUILD-INPUTS.txt`
(`5e25d41a1f412c3771a7b808598a3abf59fe3d09dc79f68586d1ecf09c1f4a20`).
Only the recorded Git commit in `BUILD-INPUTS.txt` changed. The README
links the preserved audit records and gives the historical inventory, shipped
Cargo lock and full-checkout review procedure their respective scopes.

The [previous native verification](linux-sdk-native-candidate-v1.md)
applies to the identical Cargo, Rust, schema, native pin and other functional
inputs. Its scope was the Ubuntu 24.04 x86_64 default workspace and portable
native llama.cpp builds, the synthetic consumer smoke and C ABI v1. The
metadata-only correction did not trigger a repeat native compile or model load.

## Historical and negative checks

Replayed the predecessor with the recipe blob from
`7ba446f9413e59d9560e8093b244c29957d00eab`. The replay matched the retained
`65abec809ed4970dd709c9f8719a8da403e48fd758b07ddfbf51f25b9c6fb091`
archive byte for byte. Replayed the FDEC-323 documented historical producer
`9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08` with that commit's recipe and
matched SHA-256
`5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3`.
To replay a historical command, check out its recorded producer first.
The current recipe failed closed on the FDEC-323 source, naming the first
missing required audit input and leaving the requested output absent.
The occupied-output case failed with the archive intact.

## Offline distribution preflight

With Windows Node.js 24.22.1 and the unchanged release CLI
(`2a0f7035392fee66717a3a88a92b2614b3330f1bab4b2a0cdc28b8691d66f533`),
ran `node scripts/publish/dry-run.cjs --dry-run CANDIDATE ASSET_DIR`.
The archive-only plan bound the 330489 bytes, producer commit and checksum.
Registry targets were null. The ledger tuple 0.0.9.7 served as offline
metadata. An incorrect checksum receipt was rejected with exit 1 and empty
stdout.

Built the existing verifier with
`cargo +1.98.0 build --manifest-path scripts/release/Cargo.toml --locked --offline`
into owned scratch. Used a freshly generated ephemeral test key with the
existing signer and ran the same CLI in `--signed-dry-run` mode for the actual
archive with `x86_64-unknown-linux-gnu fdec-c-abi/1 gguf/3`. Both positive
checks reported `issuance_enabled: false`. Modifying the detached signature
or changing one archive byte and regenerating the unsigned outer receipt
each produced verifier rejection, exit 1 and empty stdout. The original
bytes and checksum were restored and verified. The synthetic key seed was
deleted immediately after signing. No endpoint was contacted.

| Preflight identity | SHA-256 |
| --- | --- |
| Candidate JSON | `680a38fbefb764baf66c774145c1fb15dd4a040c36166a3dfad4dceb567550d0` |
| Rust verifier executable | `8e08889d661e0d27f4a84b236dc0d11466b0ee7e4da1a7737c83433894434260` |
| Synthetic manifest | `101ffb7470273fefd93dfefbfdba394da9e670ad30fd901bbc3957983c1f547e` |
| Synthetic detached signature | `c0c9ed480c9f65ba33d44fec558fe8d6acf2b90a3a58a20b100c80f36f4f3e86` |
| Synthetic public key | `157b911d0892cecc888f32ab73109ae3b6abe9efa8ccb688e25607a849324f94` |
| Synthetic license evidence marker | `a30435ff3dec9fb8458331b605a11d598c0052bb9f9a8f65044a04719a02ff8b` |

## Scope and restart

The added records supply artifact-local context for the source archive.
Artifact-specific redistribution review still needs current notices and
inventory disposition, production version and signed identity, reviewed
publication targets and credentials, D008 integration and independent
review, release acceptance and explicit operator approval. FDUpdate
provisioning is the administrator's action under the separate FDEC-052 gates.
Local compatibility evidence covers the stated SDK host and model-free
smoke. No model or production release was prepared by this checkpoint.
FDEC-053 remains Blocked and has no Done event or version request.

The archive scratch used a private ext4 mount with owned cleanup. The earlier
checkpoint's retained archive, receipt and residual scratch stay preserved.
The temporary publication worktree is eligible for ordinary removal after
exact remote readback of this checkpoint.
