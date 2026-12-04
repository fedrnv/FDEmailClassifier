# Search for selected calibration source commits

At published base `e333824163ce5267a39cc47904eab03d0b99efae`, an independent
agent performed a bounded, read-only search for selected calibration producer
commits `0ee4dbf13f069e69211f7cf5e680b0ab12343310` and
`cbf269e6849116d11550d7f09b4ad4e2aad5c782`. This extends the scope links in
`selected-calibration-scope-links-v1.md`; it is not a new rights decision.

Both objects were absent from the checked local Git stores, including the
15 first-level Git repositories in `C:\GitHub`, the isolated FDFiles checkout,
and the recovered producer and terminal repositories. The available authorized
Linux VPS and its two checked Git stores did not contain the objects or matching
file names in the three previously identified project directories, searched to a
bounded depth. The second authorized VPS did not answer SSH with strict host-key
checking and therefore was not searched. Other locations remain unchecked.

The agent imported the complete packs of four distinct recovered Git bundles
into separate temporary bare repositories, compared each imported object count
with its pack header, and queried both object IDs. All counts matched and
neither object was present: selected source 1234, 8,254 objects; selected source
833, 7,895; terminal authenticated source, 8,397; recovered producer source,
4,642. Another recovered bundle has the same SHA-256 as the last source and
therefore the same result. Temporary repositories were removed by the agent;
the original bundles were not modified.

A sixth bundle, SHA-256
`f42bb47138d3e3db521088878bfb5a0fe7d15e2266efdd00e5aafe801e6fa104`, has
the same advertised HEAD as the recovered producer source but a different
digest. Git could not index its pack because a compressed object was corrupt
at offset 806216; both attempts failed. Its full contents remain unknown. The
readable recovered producer source and its byte-identical copy have SHA-256
`a206df4a42fbf7d4548790fc300d5620dd9d1f12f047735d5b6d6316f59dedec`.
Matching advertised HEADs do not establish that different bundle packs have
identical contents; preserve the damaged copy and the readable originals.

This finding neither proves that the commits do not exist elsewhere nor that
the selected model or historical rights are invalid. It does not establish
the source identity or applicable rights of every later validation record.
No email bodies, private rows, credentials, actual-model inference, CUDA,
deployment, authority, or release were involved.
