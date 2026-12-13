# Damaged calibration-source bundle comparison

At published classifier base `537f009581a5203fe96784425649f9855eff8b21`,
an in-memory comparison of the two preserved producer bundles identified the
pack recorded by the damaged copy's saved checksum. This resolves the
damaged-copy branch of the bounded search in
[calibration-source-bundle-search-v1.md](calibration-source-bundle-search-v1.md).

| Copy | Bundle SHA-256 | Saved pack SHA-1 matches pack bytes |
| --- | --- | --- |
| Damaged | `f42bb47138d3e3db521088878bfb5a0fe7d15e2266efdd00e5aafe801e6fa104` | No |
| Readable | `a206df4a42fbf7d4548790fc300d5620dd9d1f12f047735d5b6d6316f59dedec` | Yes |

Both bundles have 2,234,864 bytes, identical 63-byte bundle headers, identical
version-2 pack headers declaring 4,642 objects, and identical saved 20-byte
pack trailers. The 130,450 differing bytes fall entirely in the pack-relative
half-open interval `[806849, 937921)`. Replacing that interval in memory with
the corresponding readable bytes produced the exact readable bundle,
including its SHA-256 and a SHA-1 matching the damaged copy's saved trailer.
This identifies the pack represented by the intact header and saved trailer
without editing either original.

The prior search indexed all 4,642 objects of this exact readable bundle.
Neither FDEC-231 commit `0ee4dbf13f069e69211f7cf5e680b0ab12343310` nor
FDEC-232 commit `cbf269e6849116d11550d7f09b4ad4e2aad5c782` was present.
A fresh read-only `git cat-file --batch-check='%(objectname) %(objecttype)'`
query also reported both objects missing from the current classifier store.
The previously unreachable VPS and other locations outside the documented
search remain unverified.

## Reproduction

Run the following using `python -B - <damaged-bundle> <readable-bundle>` and
provide the script on standard input. The check passed with Python 3.13.17
on the Windows development host. Git 2.45.1.windows.1 reported the two
missing objects. No objects were extracted, no files were written during the
check, and no private paths, records, credentials or model bytes were printed.

```python
from hashlib import sha1, sha256
from pathlib import Path
from sys import argv

damaged, readable = (Path(path).read_bytes() for path in argv[1:])
assert len(damaged) == len(readable) == 2234864
assert sha256(damaged).hexdigest() == "f42bb47138d3e3db521088878bfb5a0fe7d15e2266efdd00e5aafe801e6fa104"
assert sha256(readable).hexdigest() == "a206df4a42fbf7d4548790fc300d5620dd9d1f12f047735d5b6d6316f59dedec"
assert damaged[:63] == readable[:63]
assert damaged[63:75] == readable[63:75] == b"PACK\x00\x00\x00\x02\x00\x00\x12\x22"
assert damaged[-20:] == readable[-20:] == sha1(readable[63:-20]).digest()
assert sha1(damaged[63:-20]).digest() != damaged[-20:]
start, end = 63 + 806849, 63 + 937921
assert damaged[start] != readable[start] and damaged[end - 1] != readable[end - 1]
assert sum(a != b for a, b in zip(damaged[start:end], readable[start:end])) == 130450
reconstructed = damaged[:start] + readable[start:end] + damaged[end:]
assert reconstructed == readable
assert sha1(reconstructed[63:-20]).digest() == damaged[-20:]
```

## Continuation

Obtain an authenticated source store containing the two exact producer commits
and their referenced reports, or authenticated equivalent evidence binding the
selected calibration to the exact later validation source identities and
applicable rights. The protected historical return separately requires current
signed authority and independent review anchors for the exact historical input
inventories, followed by verification under the existing return contract. The
recorded reviews expired on 2026-12-05 at 20:44:07 UTC. The prepared private-use
decision materials provide evidence for a separate decision and confer no use
grant. FDEC-087 remains Blocked and FDEC-020 retains it as a prerequisite.
