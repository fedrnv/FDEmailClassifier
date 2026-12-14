---
schema: fdtasks-spec/v3
id: FDEC-323
title: "Assemble the Linux x86_64 Rust SDK source package"
type: Task
area: foundation
component: language-sdks-and-abi
epic_id: FDEC-EPIC-D005
size: medium
initial_priority: P2
initial_status: Planned
initial_dependencies: [FDEC-029]
created_at: 2026-12-14T10:27:53Z
created_by: codex
atomicity:
  outcomes: ["Produce and verify a local Linux x86_64 Rust SDK source archive suitable for an integration handoff."]
  packets: ["Assemble the locked source archive and verify a clean extracted SDK consumer with the pinned CPU backend."]
  independent_acceptance: false
  boundary_reason: "Archive contents and provenance are accepted through the same extracted consumer build."
---

# FDEC-323 Linux x86_64 Rust SDK source package

Use published source 4518c1ed7282977b35d69262d482793e85db1a34 as the starting baseline. Package the workspace inputs needed to build the public Rust SDK using Rust 1.98.0 on Linux x86_64. Retain the package and its offline-verifiable checksums locally. Document the separately acquired, exact llama.cpp CPU build source and license references and the locked Cargo inputs. Keep the existing Cargo package metadata and model admission boundary.

Implementation paths are scripts/package/rust-sdk.sh and docs/sdk/rust. Use only explicit committed source paths. Existing D008 tasks own hosted builds and publication. This task excludes registry or public upload, credentials, private data, trained weights, native policy changes and production release approval. A source build requires locked Cargo dependencies and a clean pinned native checkout available separately. Fail without updating an existing artifact if a required input is unavailable or invalid.

| AC ID | Scenario and trusted local steps | Environment and expected result |
| --- | --- | --- |
| AC-01 | Run bash scripts/package/rust-sdk.sh REV OUTPUT twice from matching source inputs. Inspect tar -tzf and run sha256sum --strict -c SHA256SUMS after extraction. Exercise bad revision and occupied output. | Linux x86_64, GNU tools. Identical archives, validated manifest, recorded source SHA and backend pin, workspace-relative dependencies and license notices, clear failure and original artifact retained. No private, model or task-policy material in the archive. |
| AC-02 | From a fresh extraction, compile and run the public example using cargo +1.98.0 run --locked --target x86_64-unknown-linux-gnu -p fdemailclassifier-example --features fdemailclassifier-core/llama-cpp. Run the existing focused native runtime test against the fixed synthetic technical fixture with the corresponding locked core feature; record the exact test case and fixture hash. | Linux x86_64 with exact Rust 1.98.0, GNU C++ and CMake and pinned CPU backend. Consumer compiles and runs, and the extracted core exercises native inference. Tests execute as local acceptance independently of package assembly. |

Risk is limited to package completeness, content boundaries and native build compatibility. Record the exact source identity, artifact hash, command, local test environment and results. Retain the handoff artifact and reusable inputs. Remove disposable outputs created for this task after verification.