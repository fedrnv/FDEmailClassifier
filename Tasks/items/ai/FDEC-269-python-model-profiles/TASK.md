---
schema: fdtasks-spec/v3
id: FDEC-269
title: "Expose selected model profiles to Python hosts"
type: Task
area: ai
component: selected-model-python-api
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-268]
created_at: 2026-12-05T16:01:00Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Expose the selected runtime's one-to-three-role profiles through the Python host and bound-result interfaces without weakening profile checks."]
  packets: ["Connect validated host profile selection to startup, result binding and fresh result reads with direct synthetic and compatibility tests."]
  independent_acceptance: false
  boundary_reason: "Startup selection and both result verification boundaries must agree before partial profiles can be safely exposed to Python."
---

# FDEC-269 - Python model profiles

## Goal and scope

The owner prioritizes optimization before FDFiles integration and requested API
configuration from one through all three selected roles. Expose FDEC-268's seven
nonempty profiles as a bounded `model_roles` tuple of explicit role names through
the existing host-controlled Python startup, high-level `Classifier` wrapper,
pending-result bind and fresh classification read. Omission or `None` preserves
the existing full-profile behavior. Reject invalid types, empty, duplicate or
unknown roles before consuming the startup bundle or pending result; never call
untrusted user conversion methods during validation. No per-request model
switching is added.

A partial-profile result must only bind and be read when the caller explicitly
supplies the same expected roles at each boundary, alongside the existing fresh
signed observation and exact input checks. Legacy full-profile calls remain
compatible. Preserve non-pickleable opaque objects, fork and cancellation
guards, existing startup ownership and independent host trust obligations.
Only use fixed invented inputs and synthetic signatures/fixtures. A test-only
profile-aware fixed-input fixture may be added behind the existing disabled-by-
default feature. Do not change real model admission, widen native hash guards,
deploy, use real mail, redistribute weights or integrate FDFiles in this task.

Allowed implementation paths: `bindings/python/src/`,
`bindings/python/python/fdemailclassifier/`, `bindings/python/tests/`,
`bindings/python/README.md`, `crates/core/src/runtime/selected/synthetic.rs`,
and this task's append-only records and first-closure version request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Seven profiles and malformed input at startup | Direct Python tests, including non-consuming invalid arguments and synthetic/native startup | Valid choices reach the exact Rust profile; empty, unknown, duplicate and unsafe types are rejected; omitted option remains full. |
| AC-02 | Bound partial results and later fresh read | Python tests for each synthetic profile, mismatched and omitted roles, changed input/status and single-consumption | Both boundaries check exactly the expected role subset and existing signed/input identities; wrong or omitted partial profile never yields a result. |
| AC-03 | Existing API compatibility and feature boundary | Focused Python tests and Rust/Python static checks on normal and synthetic builds | Existing full-profile calls still work; test-only helpers remain unavailable in normal builds; no model admission or real-mail claim follows. |
