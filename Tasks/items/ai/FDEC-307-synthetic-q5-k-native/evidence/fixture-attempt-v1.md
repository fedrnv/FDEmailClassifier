# Fixture preparation attempt reconciliation

The first `fdec307-fixture` unit exited with code 1 before loading the GGUF
package, creating either output model or invoking the quantizer. The verifier
correctly rejected a mistyped expected checksum for the existing source-only
GGUF cleaner. Its lock and private error stream remain in the first private
directory on the authorized VPS; there was no inference or generated model.

The corrected candidate uses the checksum independently verified against the
previously accepted cleaner and a separate v2 directory and unit. Its pinned
input/tool identities are compared before launch. The first attempt is not
overwritten or counted as a pass.
