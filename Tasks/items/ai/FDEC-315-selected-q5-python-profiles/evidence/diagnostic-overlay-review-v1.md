# FDEC-315 diagnostic overlay review

An independent read-only agent reviewed the proposed two-file trace overlay.
It found that the inserted static markers preserve the last expression of the
existing unsafe FFI blocks and do not print message text, model identities or
classification values. Route outcome, guard denial and native-entry markers
describe different boundaries. In particular, native entry does not prove a
completed `llama_decode` call.

The reviewer noted that `compose=fallback-833` and `compose=fallback-1234`
describe alternate composition and may be expected in singleton profiles;
they must not automatically be counted as `SafeFallback` or an error. The
separate general `origin` field records the classifier's actual fallback
origin. The review was static: compilation, synthetic controls, trace ordering,
private-source identity, installed-wheel equivalence and selected cases remain
to be checked. The reviewer shares the workspace and did not execute a model.
