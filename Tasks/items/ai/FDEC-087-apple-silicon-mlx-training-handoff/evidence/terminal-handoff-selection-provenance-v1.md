# Terminal handoff and selected-provider provenance

On 2026-12-01, the separately supplied encrypted terminal authority container
was authenticated and opened in memory using the supplied private-share
passphrase. The terminal consent authority matched the previously verified
ledger authority. The terminal handoff authority matched its manifest, its
handoff receipt HMAC verified, and its source bundle matched the authenticated
manifest's size and SHA-256. The authenticated terminal source revision is
`91f4696c8b1513904e9b86fbeccc7fd2fe6a1bed`. The supplied terminal checkpoint
archive contains no transition-named record. This check authenticates these
specific bytes; it does not prove a transition, active-consent admission, a
successful return, or authorization to release a model.

The terminal PEFT archive contains the step-1500 adapter and its export and
numeric-comparison reports. It does not contain either selected provider's
training evidence. The supplied source-runs archive contains source-run data
and receipts, but no selected-provider checkpoint, split or review evidence.
The frozen selection bundle, whose exact bytes are bound by the previously
authenticated evaluated-package manifest, identifies the two selected general
providers and their recorded fit tasks:

| Provider | Fit task | Checkpoint receipt SHA-256 | Fit verification SHA-256 |
| --- | --- | --- | --- |
| `1234_step960` | FDEC-223 | `ea0115c410fb2612be5c70d5904755b66335953f9686521b1ef281cb6fb594b4` | `e6db19657844706ef3cf30684dc9e4aa4150b1d7e3cd7ad8dd4f5e6f04a34928` |
| `833_step650` | FDEC-215 | `8db205f773f7e14a89c86992973baac9839c4bf303314cff9a0699cb92d3692f` | `ad9811b80148c4e422800eccadb097a9801b6657ad6db110bb9d5f9aef2c4c20` |

These are references recorded in a selected bundle, not independently verified
provider receipts. The protected transfer includes neither the identified fit
evidence nor enough per-record provenance to establish current admission for
these providers. Their source revisions differ from the terminal handoff.
The owner has been asked for the original fit, handoff, split, review, consent
and inventory documents for both providers, without weights, messages or keys.
Their availability and validity remain unverified. The separately authenticated
historical formal handoff remains blocked by its current-consent mismatch.

No keys, private messages, raw records or model payloads were written to Git or
printed. No corpus inference, model release, FDFiles activation or task closure
occurred.
