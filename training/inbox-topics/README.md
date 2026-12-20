# Compact Inbox topic model

Generate the artifact locally with the standard Python library.

```sh
python training/inbox-topics/fit.py --out compact-topics.json
```

The version-1 artifact contains the existing topic labels, a vocabulary of
supervised positive log-likelihood weights, and minimum score and margin
thresholds. It uses binary token features for each normalized field. The
Rust evaluator gives a subject match twice the contribution of a body match
and returns one topic or abstains. The weights come from 120 original
synthetic English and Russian scenario descriptions in `fit.py`. The artifact
contains neither mailbox data nor weights from other models. The source
and scenarios use the repository's [Apache-2.0 license](../../LICENSE).

The v2 use grant for `fdfiles-private-topic-classification/v1` binds the
artifact's exact SHA-256 as its manifest digest, the SHA-256 of the UTF-8 bytes
in `DESCRIPTION` as its description digest, and the language scope `und`.
An independently trusted host supplies the issuer, installation, current
status, revision floor, clock and applicable authorization. See
[the Python SDK topic session](../../bindings/python/README.md#host-controlled-topic-only-cpu-session).

The held-out [measurement scenarios](../../benchmarks/inbox-topics/corpus.py)
are authored separately from training. They check category differentiation,
abstention and request behavior. They provide no estimate of real mailbox
quality, language coverage or calibrated confidence.
