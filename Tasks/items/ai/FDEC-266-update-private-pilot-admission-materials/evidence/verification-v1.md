# FDEC-266 admission-material supplement verification

Candidate based on published classifier claim `0d040d1` and FDFiles
`2d8fcc61`; developer-policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The outcome is an evidence supplement, not model or mailbox admission.

## Focused checks

* Manually compared the candidate identity, HMAC interpretation, provider and
  specialist lineage, calibration gap, review-anchor and expiry boundaries,
  held-out metrics and FDEC-265 CPU result with the cited project evidence.
  Checked the pinned Qwen license and current Gemma terms directly on
  2026-12-05; historical and current terms were not assumed identical.
* `python -B C:/Users/Administrator/AppData/Local/FDEmailClassifier/audit-tools/fdec266-check.py`:
  PASS for exact selected hashes, dated review, quality, CPU observations,
  corrected FDS-2041 test count, cited evidence paths and FDS-2005 closure.
  The local checker byte SHA-256 is
  `3500b50938ba6a96471ae75b5653ddc6526dcf43528af7f081fe15903e34508e`.
* A separate independent agent checked all four exact package and calibration
  hashes against the protected original, and reviewed the source/terms
  distinction. It identified the need to say cgroup memory, provide precise
  FDEC-104 and review-expiry references, and specify cloud/external mail-content
  export; these points were corrected and re-reviewed. This was source and
  document review, not a human legal opinion or a repeat inference.
* A second independent agent reviewed FDEC-265, FDS-2041 and FDS-2006/2008
  technical claims and the owner's automatic-sorting objective. It identified
  an ambiguous suggestion that a per-message correction UI already exists;
  the document now describes feedback and explicitly marks that interface as
  unestablished. It also checked the published FDS-2005 Distil retirement.
* Independent metadata search rechecked the selected classifier description,
  current Git objects, bounded directory names on the local workstation, WSL
  and authorized VPS, and names in selected ZIPs. The two FDEC-231/232 source
  reports were not found in that scope. This does not establish their absence
  elsewhere or show that their missing terms are a prohibition. Prior search
  limitations, including one damaged bundle, remain in the cited evidence.
* `gitleaks dir --no-banner --redact=100 <supplement>` using local gitleaks
  8.30.1: PASS after the review corrections; no leaks detected. Manual review
  found no mail bodies, private rows, account identities, credentials, weights
  or claimed signature. `git diff --check` is checked at staging.

The reviewed supplement byte SHA-256 is
`a2b9c705e1365f298743c9df57e2ecd0d7b87ccfc2b55e45b93e67fd0126ec30`.
Model-use rights, mailbox-specific authority, qualified issuer, actual FDFiles
integration, acceptance and release are not established by this task.
