# Python extended startup boundary verification

At published source `48717f3dea9881aafd685a7163e62515320534c6`, the Python
host API already passed `startup_timeout_seconds` into the Rust `Limits`
constructor without its own 60-second cap. FDEC-026 expanded that constructor
to accept a finite maximum of 300 seconds; the Python default remains 60.
The host tests now check rejection of zero, Boolean and 301, acceptance of 61
and 300 before bundle consumption, and a real native CPU start using 300 on
the public random technical GGUF. Documentation records the permitted range
and the unchanged limitation that timeout does not interrupt an active load.

On the authorized Linux VPS, a new isolated source archive of published HEAD
was verified at both ends, extracted into a new directory and built offline
with the locked Python manifest, the ordinary `native-cpu` feature, the pinned
llama.cpp source and CPython 3.13.5. Source archive SHA-256:
`d7a090764c0db4015d1ac20f6774a3adda58d2ba08432a6b5c87340b186c747e`.
The modified host test was transferred separately and matched the local bytes;
it was not part of that published archive. An independent agent checked all
82 relevant source files against HEAD: 28 matched byte-for-byte, 53 matched
after CRLF normalization, and the sole remaining file was the intentionally
updated test. The actual wrapper has raw SHA-256
`458463181f2cf08602dfeda5c2accce3fd8abe2c53bf1890e6e869eb0f871e47`
and normalizes to the published wrapper identity. The resulting extension has
SHA-256 `9182e1480b355bde2e4f1e451e68f0dfa2844f5c420e616b2634f4d107c5b0d6`;
its dynamic libraries resolved and an independent `-I` import confirmed the
exact module paths and absence of `_synthetic_*` exports. This is a local Linux
extension, not a Linux wheel or released package.

Using that ordinary extension and the pinned public synthetic fixture, Linux
`python3.13 -B -m unittest -v test_host_runtime test_host_startup_timeout`
passed all six tests. This includes the successful high-level 300-second
configuration and the controlled native-loader timeout test that retains the
candidate quota until the blocked loader exits. No test actually waits 300
seconds; the long value is a bound, not a performance guarantee.

On Windows CPython 3.13.17, a new ordinary `native-cpu` wheel was built with
locked offline dependencies, pinned llama.cpp and the current runtime source.
The first attempt failed because the separate build directory exceeded Visual
Studio path limits; a new shorter build directory succeeded. The wheel SHA-256
is `96f906b4f58a2ba039433306e9db69b9fe5f124019c745d954e006005a582079`.
Installed in a new local virtual environment, `python -B -m unittest discover
-s bindings/python/tests -p 'test_host*.py' -v` passed five tests including the
actual technical CPU worker; the Linux-specific loader-interposition test was
explicitly skipped. The wheel exposed no `_synthetic_*` attributes. Both
ordinary artifacts remain local and have not been released.

`git diff --check` and Python syntax parsing passed. An independent agent
reviewed the boundary tests and documentation; it did not run the test suites.
The two modified file identities are:

- `bindings/python/tests/test_host_runtime.py`: `1bddd910900b57276781a691843817e068d0201b511e579b5c0cbd8bb197277f`
- `docs/sdk/python/README.md`: `45257286aad3d859c375c11bcdc61dd72fc474cf7808931a6123a1d065c36f84`

FDEC-032 closure remains gated by the approved Epic overlap. Real weights,
real mail, CUDA, model rights and actual authority were not part of these
software tests. FDEC-265 must separately revalidate and run its selected bundle;
FDFiles still needs a bounded way to request a longer-than-default startup.
