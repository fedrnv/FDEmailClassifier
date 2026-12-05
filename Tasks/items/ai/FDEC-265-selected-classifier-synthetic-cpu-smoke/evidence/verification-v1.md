# Selected full-classifier synthetic CPU verification

After the two recorded FDEC-265 startup timeouts, the owner-authorized private
Linux VPS ran the exact selected bundle through the ordinary bound Python CPU
API on one invented subject and body. The earlier component and metadata
identity checks and the narrow use assessment remain in
`startup-timeout-v1.md` and `private-diagnostic-assessment-v1.md`. The new
ordinary Linux extension was built and verified under FDEC-032; its SHA-256 was
`9182e1480b355bde2e4f1e451e68f0dfa2844f5c420e616b2634f4d107c5b0d6`,
and the actual CRLF wrapper byte SHA-256 was
`458463181f2cf08602dfeda5c2accce3fd8abe2c53bf1890e6e869eb0f871e47`.
The new script `full_smoke_v3.py`, SHA-256
`734764698a65e0f560043140e0f4b9c261d97c0f24e9d6eeb7d1fb6b821998d6`,
checked these identities, every selected cache file hash and size, protected
permissions, module paths, and the absence of synthetic native exports before
model loading. Prior attempt files were retained separately.

The isolated service used CPython 3.13.5, two CPU threads, queue capacity one,
2,048-token context, 300-second startup and request limits, 12 GiB cgroup
memory maximum, no swap, private network namespace, restricted socket
families, disabled core dumps and a 15-minute external service limit. Runtime
properties were observed while the service was active. Its protected progress
record reported `complete`, schema-valid `classified` status and one topic;
the total script duration was 329.91 seconds including identity and snapshot
preparation, model loading and request processing. Peak cgroup memory was
9,036,894,208 bytes; the saved cgroup event counters showed no maximum, OOM or
OOM-kill events. The transient service journal reported successful
deactivation, 331.170 seconds wall time and 533.001 seconds CPU time. The unit
was later collected, so default values returned by `systemctl show` for the
missing unit are not treated as exit or runtime evidence.

The actual native route loaded both general providers and the base encoder,
invoked both general classifications, extracted security features, evaluated
both specialist scores and applied both calibrations. The resulting object was
bound to the same candidate and synthetic input and passed the strict v1 schema
check. The route permits fallback if one general outcome is unusable, and the
saved aggregate does not establish whether fallback occurred or reveal the
specialist decisions; calibrations may abstain and malware remains unassessed.
No model-generated text or classification values were placed in Git.

An independent agent reviewed the protected aggregate, service journal and
the selected route, without rerunning the model. This single synthetic input
does not establish model accuracy, current rights, genuine issuer or mailbox
authority, behavior on real messages, FDFiles activation, or release. The
test grant and clock were explicitly artificial. FDEC-087's original return,
unresolved provenance and all real-use gates remain independent. The Python
and FDFiles defaults remain shorter than the settings used here; integration
must expose and verify suitable bounded settings. Python syntax parsing and
`git diff --check` passed for the new diagnostic script.
