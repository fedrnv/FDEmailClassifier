# FDEC-298 first build attempt

The first protected preparation completed and verified the retained FDEC-297
inputs. During the subsequent isolated build, independent review identified
that the initial diagnostic logged only a generic provider error when an
oversized prompt failed in the tokenizer guard, before generation. That was
insufficient to distinguish this boundary from other errors. The build was
deliberately stopped before technical tests or selected-model inference, so a
changed diagnostic can be built instead. This was an intentional interruption,
not an accepted successful or failed model result.

At reconciliation the transient `fdec298-build.service` was absent/inactive
and its cgroup was absent. The controller had exited with an unresolved-start
message because its unit was stopped; its marker, initial source, partial
targets and private logs remain under `/root/fdec298-context-20261206`.
An absent unit is not treated as a successful terminal proof. The revised
candidate uses a distinct private directory and unit names, with fresh code
bindings, and must verify the old protected inputs again. No previous
selected-model inference was retried.
