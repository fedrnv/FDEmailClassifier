# Selected-route quoted mail input

Published resume `57908f8`; developer-policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The selected general classifier and security encoder previously rejected both
`<` and `>`. The latter prevented ordinary plain-text quote markers from being
classified. Both paths now preserve `>` without changing the producer's
canonical JSON; `<` and hence the selected vocabulary's identified control
tokens remain rejected before the model is invoked.

The pinned selected-package manifest SHA-256 is
`c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689`.
The previously authenticated package identified the base, 833 and 1234
GGUF files by SHA-256 `6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e`,
`7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734`, and
`af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f`.
Their private archive was already verified in `original-host-evaluated-model-v1.md`.
Read-only parsing of their GGUF tokenizer metadata found the same 151,936-token
vocabulary and type digest `e9718a904ecfcead980a0a69474071927cf52baed3a3b6a37dba3697a6275c11`
in all three. No unknown, control or user-defined token or explicitly marked
special-token ID lacked `<`. A search of direct text matches in the pinned
llama.cpp special-token autodetection section also found no matching candidate
without `<`. The inspected clean llama.cpp source was commit
`29b52d398b294509746ec0a3f28948a3107c0213`, `src/llama-vocab.cpp` SHA-256
`8e8056cc62ef7855476e12082a91554e484ebf87db323e2612d6c59e6fbe989c`.

The private, read-only inspector has SHA-256
`1b50ada8c3a31c8e492751e20b9198a3c53b51a8f225a25e869967eda193af82`.
Command: `python <protected-inspector> <authenticated-evaluated-zip> <pinned-llama-vocab.cpp>`.
It prints only component names, vocabulary digests, counts and zero/nonzero
boundary checks; it does not load model weights or read email records. This
static, exact-package check is not a guarantee about other model vocabularies,
future llama.cpp versions, model-use rights or numeric inference parity. An
admission bridge must bind the models and encoder to the verified vocabulary;
this change does not implement that bridge.

Windows local Rust, synthetic prepared messages, mock model responses and
encoder features; no trained-model inference, real mail or CUDA:

- `cargo test --locked -p fdemailclassifier-core classifier --lib`: PASS,
  19 tests. The new general and specialist cases preserve `>` in subject and
  body exactly. Both inputs continue to reject control-token strings in either
  field before model access; invalid outputs and prior boundaries remain covered.
- `cargo test --locked -p fdemailclassifier-core runtime::selected::tests --lib`:
  PASS, nine existing direct-consumer tests, including fallback, cancellation
  and isolation. This is not a Python-to-model integration test.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`:
  PASS. `cargo fmt --all -- --check`: an initial formatting-only failure in the
  new test was corrected and the check then PASSed. `git diff --check`: PASS.

Reviewed Git blob IDs in order: `classifier/mod.rs`
`6993daf0743676562c10b47a96cc274868ba2af4`; `classifier/security.rs`
`cc793e0ae4595ce700751873f8c84bad8164d818`; `classifier/tests.rs`
`0cd4ba2a2588aec041ee89ec930f8f42d96f5ce1`; `classifier/security/tests.rs`
`0b028c7a14b0492590e95a7731264028763f0f21`; and `classifier/README.md`
`5cec0848925b3ebdf24d69e9544013ede96373b0`.

This is software-only progress; FDEC-024 closure, D003/D004, model admission,
real-mail processing, FDFiles activation and release remain open. No cleanup
target previously denied by automatic policy was touched.
