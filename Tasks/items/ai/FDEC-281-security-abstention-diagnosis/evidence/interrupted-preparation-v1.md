# Initial preparation failure

The first input-verification candidate loaded the Python binding with system
Python 3.14 even though that extension was built for the private Python 3.13
environment. The process segfaulted before producing a diagnostic corpus or
starting model inference. The system had a zero core limit; no Python crash
file was found in the VPS crash directory. It had read the invented corpus and
aggregate metadata before the failure; no real messages were involved.

The corrected candidate retains system Python for the cryptography-dependent
identity verifier and invokes the matching private Python 3.13 binding in a
separate clean process for field normalization. Both processes disable core
dumps, and the subprocess rechecks the exact runtime and retained corpus before
using them. This is a changed candidate, not an unchanged retry. The failure
is retained as evidence and is not a model or classification result.
