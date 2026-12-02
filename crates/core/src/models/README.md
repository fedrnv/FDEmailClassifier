# Local model snapshot memory

`Registry::with_budget` takes a maximum size for one snapshot and a total
budget for all snapshots created by that registry. `Registry::new` preserves
the original constructor and defaults the total to three times the per-model
limit. Active, previous, prepared and externally retained views share the same
accounting; cloning a view does not copy its snapshot. A reservation is released
only when its last owner is dropped. A full budget returns `BudgetExceeded`
without changing the current selection. Preparation rejects a file whose length
changes during its bounded read and verifies the requested digest before use.

The budget accounts for snapshot vector capacity, including in-progress reads.
It is not a process-wide RSS cap: independent registries, native model contexts,
allocator overhead and sealed Linux file copies are separate resources. Cache
checksums are not authority to use a model, and the registry does not issue
production model-admission tokens.
