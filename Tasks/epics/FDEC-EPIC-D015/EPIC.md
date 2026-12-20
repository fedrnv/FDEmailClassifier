---
schema: fdtasks-epic/v4
id: FDEC-EPIC-D015
title: "Bounded-latency Inbox topic sorting on the current VPS"
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-20T06:59:50Z
created_by: "owner-requested Inbox latency Goal"
---

# Bounded-latency Inbox topic sorting on the current VPS

Classify individual Inbox messages through a locally admitted learned topic
model on the current VPS. After warmup, each sample in the frozen acceptance
run must complete in 150 ms or less and their arithmetic mean in 60 ms or less.
Preserve request-bound version-1 results and safe abstention. Use an isolated
host-controlled run, with exact artifact and workload evidence. See FDEC-336
for the measured boundary and authorized inputs. Planning base: c2161447d9fe5f3b4f3b07865c9621244cf9fd29.

## Membership

- FDEC-336
- FDEC-337
- FDEC-338
