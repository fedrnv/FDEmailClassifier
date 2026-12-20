# FDEC-331 focused verification

Published claim **61cc98f2c0f7c0a4522de3a67f5289a27218c057**. Tested and published source **4a684877fc4e82cef603c4f33b8807150e9637bc** with
tree **ac8de0220c9127049bb08b0022f5a3420242fcee** under FDTasks 5.13 policy **195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a**. Windows 64-bit,
PowerShell, Rust 1.98.0 (88d9e12ae), Cargo 1.98.0 (797e8a9bc), locked core
dependencies and default features.

- AC-01 and AC-02 passed with **cargo test --locked -p fdemailclassifier-core models::selected::topics::tests**.
  Five synthetic tests checked the two-role cache at its exact aggregate cap,
  retained snapshots, content and size substitutions, canonical prompt and
  language, stale and revoked status, role and installation scope, forbidden
  manifest roles and paths, symlink rejection, and release of failed reservations.
- AC-03 passed with **cargo test --locked -p fdemailclassifier-core models::selected::tests**.
  Twenty-one full selected and profiled compatibility checks passed. The two
  original-manifest and producer-description checks are explicitly ignored because
  they require original authenticated archive inputs.
- **cargo test --locked -p fdemailclassifier-core models::selected::use_authority::tests**
  passed nine checks. The first candidate compilation exposed the existing
  verifier fixture's dependency on its internal helper. The final candidate
  keeps that helper and passes the focused test.
- **cargo test --locked -p fdemailclassifier-core models::tests** passed thirteen
  checks covering the shared snapshot loader and budget, including symlinks,
  partial failure and concurrent reservations.
- **cargo fmt --check -p fdemailclassifier-core** and **git diff --cached --check**
  passed. The production task validator replayed the exact staged source.
  This check ran on the owner-authorized manual route. Native FDTasks 5.13
  admission remains unqualified.

The cache and signatures were synthetic. The original source reports for
FDEC-231 and FDEC-232 were absent from the supplied records. Actual model
delivery, CPU runtime integration and the independent review are governed by
the accepted D014 records. The test fixture directory was checked empty after
all tests.
