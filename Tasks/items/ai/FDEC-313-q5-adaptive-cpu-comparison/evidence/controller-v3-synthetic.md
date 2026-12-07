# FDEC-313 controller v3 synthetic qualification

Published candidate `22772f9` was packaged from tracked source without private
inputs. Its source archive, manifest, controller and entry SHA-256 values were
respectively `e458c685d54ea45439c3304eaa56f87bfe54a695d45b61f0b877e2f4aef22620`,
`dc4c6de67763cd0849a62064f7405e2e5aac2dbf066832f52ffc67f0c888943b`,
`ac95d0b58032c8295af01d0feb425888c28cd4a86937d21a6970a8304849e2ac`, and
`726dc7d86bd10cbb8a37e1ae8b7e5bfddeafd43479c2475360e00d38e261ac32`.
The transferred archive and the extracted entry, manifest and controller pins
were independently checked before execution in a clean environment.

Before synthetic qualification, an intentional private-start negative control
returned refusal. The private unit was absent, and no private intent or
destination was created. The distinct `fdec313-launcher-preflight-v3`
synthetic unit then passed live isolation and identity checks, completed and
was reconciled. The negative control was not retried unchanged: the successful
synthetic proof subsequently changed its prerequisite state. No private input,
selected model, real mail or inference was used in either control. The v3
proof qualifies only this exact source manifest and the bounded private
preparation workflow; it does not establish accuracy, model-use rights,
deployment readiness or production authorization.
