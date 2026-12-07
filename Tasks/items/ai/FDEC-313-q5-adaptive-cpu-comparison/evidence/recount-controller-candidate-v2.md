# FDEC-313 dual recount candidate

The v2 private recount runs the primary calculation and an independently
authored calculation on the same authenticated records. It compares every
primary field with type-exact independent results, including the 24 short
structural result pairs, security transitions and resources. Both share the
qualified trace parser, strict parser, input authentication and isolated unit;
those shared components are a limit of independence. The single long-case
outcomes and comparisons remain private. Equality is structural JSON-object
equality, not a claim about original wire bytes.

On 2026-12-07, 45 focused synthetic tests passed, including agreement between
the two calculations and failure of malformed, incomplete or inconsistent
records. A separate agent reviewed the integration and its independence
boundary. Its read-only VPS check confirmed the exact 35-file inventory, every
file digest, root-private permissions and these public code pins:

- Code manifest: `515a8774f29bb7d043c66079bc35a54cd9be9d4c59bfd93a21ca4b20c1ca7b5e`
- Controller: `9ed2c943fc355ab2ea9eff7d82a936edd1b76ea0892eddcf55277cb814237041`
- Entry script: `e42c7416501bf4f8863d28c531e2adbaa8994a5328ab5c353e011d10b9bfb024`

These are code identities, not model identities. The earlier unrun v1
candidate remains retained. V2 has not yet passed its separate synthetic VPS
qualification and has not recounted selected cases.
