# Selected specialist artifact format compatibility

At classifier source base `4999d7b096a882f0f85bcb187f7683c02f7b4985`, the
previously authenticated selected archive was inspected locally and read-only.
The selected `spam` and `phishing` safetensors heads and their calibration JSON
were streamed from that archive to the current Rust security artifact parser.
The two head digests and two calibration digests were bound to the previously
verified selection; each head and corresponding calibration parsed successfully
for the `und` group. Wrong head and calibration digests were separately rejected
for each specialist. This is format and hash-binding evidence, not inference.

Windows local CPU; `cargo build --locked -p fdemailclassifier-core --lib`
followed by `rustc --edition 2024 <protected-check.rs> --extern
fdemailclassifier_core=<current-debug-rlib> -L dependency=target/debug/deps`
and `python <protected-run.py>`: PASS for both artifact pairs and four digest
rejections. The Rust inspector SHA-256 is
`861990043edf1baf20734901f0a9b9554479ba31cd954e06fb42c7cfd96e63dc`;
the ZIP streaming wrapper SHA-256 is
`8247f1d37edc1c3d9610ecbab39ff98454b7691115c0e8d56cdbc00ca7b55946`.
The parser source SHA-256 is
`e95989a30fcd2e14f3de411eb5ba40ee64d819d6cc2e4c437b243b296691eb44`.
Only the small specialist artifacts were loaded in process memory; no artifact
copies, model values, real messages, keys or credentials were printed or put
in Git. The local inspector source and binary contain no weights or messages.

This does not validate GGUF execution, numerical parity, quality, current
consent, model-use rights, trusted bundle admission, FDFiles activation, CUDA,
or release. Historical held-out security results remain limited: the
specialists abstained on all measured spam/phishing positives in that evaluation.
