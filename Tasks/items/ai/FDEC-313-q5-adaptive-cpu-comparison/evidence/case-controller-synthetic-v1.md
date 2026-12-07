# FDEC-313 case controller synthetic qualification

On 2026-12-07 the published candidate controller, receipt verifier and
aggregate routines passed 23 local synthetic unit checks. The independent
read-only review identified and the candidate corrected the three-hour live
unit budget, parser digest binding, bootstrap inventory, receipt identity,
complete-pair denominator and aggregate type/privacy issues. No individual
result or protected input is included in this evidence.

On the authorized VPS, controller entry, controller and code-manifest hashes
were checked against the transferred files. A selected-denial start before the
synthetic qualification was refused without creating an intent. The synthetic
controller unit was then released after live isolation checks, completed with
exit status zero and was reconciled. This stage did not run the selected model.

The candidate pins are the public code-manifest SHA-256
`165248e3289b1c94bc76a3d0d0c63410c36a1e650f48006ed5f974f7d662eb7a`,
controller SHA-256
`a2eed777d64d962eb2eeda0741fef887e19b9279a5b20f1f32d23f80b93c0781`,
and entry-script SHA-256
`a45b3380d8b50283b65b863197d1a77544242f1d7c0c50c693fab3241bca6505`.
Those pins identify controller code only and are not model identities.
