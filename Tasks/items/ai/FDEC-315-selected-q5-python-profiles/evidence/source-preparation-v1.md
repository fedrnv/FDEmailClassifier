# FDEC-315 source preparation checkpoint

After the FDEC-315 claim was published, a public-code archive was made from
commit `92c0a29d2d264e056297000394e06a2784b0b4ce` with the root Cargo files,
license, `bindings/python`, `crates`, `examples` and `training` paths. Its
SHA-256 is `b2878feedfa34cc0ad2e80063f93b6529bee186b92f79c7064c51234a5303206`.
The archive is 2.7 MiB as reported on the VPS and contains Git-tracked source,
not weights, credentials or message data.

The same archive hash was observed after transfer to the owner-authorized VPS,
where it was extracted into a new root-private FDEC-315 directory. A `tar -df`
comparison against the archive returned zero; the Python quantized binding and
native inference source files were present. This checks archived entries, not
an independently verified compiler, complete source inventory or build output.
The local source archive and private VPS staging directory are retained for
the next task step; no prior task artifacts were modified.

The independent scope assessment is recorded separately. No wheel was built,
no selected model was loaded, and no inference or selected-profile measurement
was performed by this checkpoint. The task remains In Progress.
