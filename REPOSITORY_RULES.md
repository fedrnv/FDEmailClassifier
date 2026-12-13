# FDEmailClassifier repository rules

- Use Rust for production. Python is limited to training and Python bindings.
  Keep public contracts versioned and preserve the stable C ABI.
- Keep one active development Epic by default. Published owner exceptions
  remain effective within their accepted scope.
- Run accepted focused checks locally. Use targeted local integration gates
  and independent review for development Epic closure.
- Use explicit workflow dispatch for hosted build, package, publication and
  cleanup. Run acceptance and integration tests locally. Retained build
  artifacts are eligible for manual cleanup when strictly older than ten days.
- Keep public code and documentation in English. Keep credentials, secrets,
  email bodies and private training data out of Git. Never log raw email.
- Require explicit operator authorization and license and integrity checks
  for release and model publication. Document the license audit before
  redistributing a model or dataset. Fail closed on uncertain security or
  licensing.
