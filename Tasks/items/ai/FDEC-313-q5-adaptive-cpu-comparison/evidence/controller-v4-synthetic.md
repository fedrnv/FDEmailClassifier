# FDEC-313 paired-build controller synthetic qualification

Published candidate `6c5b2e4` supplied the build-capable controller and its
complete pinned helper inventory. The archive, manifest, controller and entry
SHA-256 values were respectively
`5ef93f58139a96803240a0812f5632ce77d833a5dcaddae1303edbe47f608fd4`,
`cd8c6c23247cbffff627c95b0b7734dadadd1ffce5df99a4153c7ddf936ca96b`,
`040bbaf5f201b223679978fa5111df8200f8b5371de8ae7ac8df414c43fbc487`, and
`387547411fc692ca5679a82290ab3168d42d61ffa8d7e0c19c5189ffd57af1b6`.
The archive and extracted pins were checked before the clean-environment run.

A deliberate build-start attempt before synthetic qualification refused
without creating a build unit, intent or output directory. The distinct
`fdec313-launcher-preflight-v4` synthetic unit then passed live isolation and
process-identity checks, completed and was reconciled. The negative control is
not treated as a build failure or repeated unchanged: the successful synthetic
proof changed its prerequisite state. No private build, model inference, real
mail or distribution occurred in this control. The synthetic proof applies
only to the exact candidate manifest above.
