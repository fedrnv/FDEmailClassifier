# Selected full-classifier CPU startup checkpoint

At published base `ccae8bb`, the authorized private Ubuntu WSL source was
checked against the previously authenticated selected manifest
`c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689`
and description `5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249`.
All three required GGUFs and five small components matched their manifest
hashes and sizes. The exact eight components and the two metadata files were
transferred over strict host-key-checked SSH to a new root-only directory on
the owner's authorized Linux VPS. The two general providers had already passed
the separate FDEC-264 component diagnostic. No raw email or historical
training or evaluation rows were transferred.

The host's ordinary CPython 3.13.5 CPU extension SHA-256 was
`edcda3324040434ccd3cde0aab4d9911198426fda0371932f5d76971035763a1`;
its wrapper SHA-256 was
`cb2229274249218ba92080d2c1c436e105ae23c825be15a4702e3ceeeda9def4`.
The harness used a public, fixed synthetic test key and simulated clock. This
is not an actual issuer, current grant, model admission or mailbox authority.
Both isolated invocations verified all copied inputs again before calling the
native API. They used a 12 GiB cgroup memory maximum, no swap, a 15-minute
external service limit, private network namespace, restricted socket families,
disabled core dumps, and bounded context and request time. The only possible
request was one invented subject and body. Both services subsequently exited;
no background classifier worker remained in either service cgroup.

| Attempt | CPU quota / threads | Outcome | Total elapsed | Peak cgroup memory |
| --- | --- | --- | --- | --- |
| 1 | 200% / 2 | `TimeoutError` during `start_classifier` | 126.99 s | 8,921,309,184 B |
| 2 | 400% / 4 | `TimeoutError` during `start_classifier` | 131.28 s | 12,123,435,008 B |

The Python API permits at most 60 seconds for startup; that limit applies to
the entire sequence of loading both providers and the base encoder. Total
elapsed above includes separate identity and snapshot preparation before the
60-second startup interval. No classification request was submitted, so these
attempts do not establish end-to-end inference or produce a classification.
The second attempt's protected stderr was empty. These measurements do not
identify which model load was slow or prove the cause was CPU, I/O or memory
pressure. The second peak approached the cap, and four threads did not resolve
the timeout. Do not retry repeatedly or claim that a timeout passed.

The diagnostic scripts had these SHA-256 identities; the latter three were
also matched against their copies on the VPS:

- `prepare_inputs_v1.py`: `84c6188c225e78ae56398f07e310efcd35725f059aacd81e547fdf8088da4cf5`
- `test_authority_v1.py`: `62a0c77c165269526ef71e715709f69dd396467083a087ff94065212bf111a28`
- `full_smoke_v1.py`: `a5704efacdc93cd207b1cc5327d6dc5a60358bdf2d946b954d4e8ec23d25a883`
- `full_smoke_v2.py`: `0110449169c4b848303fb2cea75523356c40d2a9ac1fd2ca930f865ea79fcf91`

Local Python syntax parsing passed for the initial three scripts; the second
smoke script differs only in the requested thread count and also ran to the
reported timeout. An independent agent reviewed API ordering, resource bounds,
interpreter isolation and module identity, but did not run the model. The next
work must investigate and correct or appropriately qualify the bounded startup
limit before resuming this exact diagnostic. FDEC-087, actual rights and
trusted authority, real-mail use, FDFiles activation and release remain open.
