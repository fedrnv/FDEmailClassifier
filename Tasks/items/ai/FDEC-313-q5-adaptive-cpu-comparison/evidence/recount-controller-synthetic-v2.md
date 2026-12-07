# FDEC-313 dual recount synthetic qualification

On 2026-12-07 all five selected-case stages were reconciled before the dual
recount. A recount start before synthetic qualification was refused without
creating its intent. The separately pinned v2 synthetic unit then passed live
isolation checks, exited successfully and was reconciled. The controller
subsequently released the private recount unit with its bounded resources and
network restrictions. The synthetic stage did not run a model or read an
individual classification result.

The recount combines independently authored arithmetic on authenticated data;
its shared trace parser, strict parser, input authentication and isolated unit
are explicitly not independent. No output equivalence or final result is
claimed until the recount and review finish. The prior v1 candidate remains
retained and was not executed.
