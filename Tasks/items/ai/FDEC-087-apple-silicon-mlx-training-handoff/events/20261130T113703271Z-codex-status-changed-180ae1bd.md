---
schema: fdtasks-event/v3
event_id: 180ae1bd-4f64-4c52-a932-1309b670af6f
task_id: FDEC-087
event_type: status-changed
created_at: 2026-11-30T11:37:03.271Z
actor: codex
base_revision: "8f2626101d0bdb902bea18f54e34cf8ece32599e"
server_revision: null
---

Blocked -> Blocked. On the original workstation WSL Ubuntu 24.04, the exact
producer source `fd4d8fbf539862da2172ccf46509d3e9e19837c5` was checked out
from the returned source bundle after its SHA-256 matched
`a206df4a42fbf7d4548790fc300d5620dd9d1f12f047735d5b6d6316f59dedec`.
Under Python 3.12.3, from that checkout,
`python3 -m unittest discover -s training/splits -p test_disk_inventory.py -v`
exited 0: nine synthetic tests passed in 4.303 seconds, including private
permissions, link rejection, changed records, replay and stale authority.
Temporary synthetic fixtures were cleaned by the tests. A separate synthetic
probe exercised the actual producer `require_private` with a private file,
public file mode and hard link: all outcomes matched the expected guard.

This validates only the compact reader fixtures and does not qualify the
complete receiver, authenticate actual data, verify MLX/PEFT inference, or
complete the task. The new WSL environment lacks the pinned PEFT runtime,
compiler and converter prerequisites; current data/owner authorization and
full Stage C verification remain required. The Mac training and held-out
quality evidence remains valid. No credential, private content, task closure
or version request is included.
