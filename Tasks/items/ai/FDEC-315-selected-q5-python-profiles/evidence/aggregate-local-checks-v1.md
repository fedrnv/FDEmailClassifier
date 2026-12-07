# FDEC-315 aggregate local checks

At published source `adaa227`, the task-scoped synthetic Python tests were run
from the published scripts and their exact referenced Rust source files.
Windows `python -B -m unittest discover -p 'test_*.py'` passed 39 tests with
seven skips: six require POSIX no-follow support and one requires OpenSSL.

A Git archive of those published task scripts and two referenced public Rust
files had SHA-256
`d9a8d2a962ddd5bc57ee2418643a44c2c97d10bb57179539ddb3c636ee9057e2`.
The transferred archive matched on the authorized VPS and was extracted to a
new root-private directory. Linux `python3 -I -B -m unittest discover -s
<extracted task scripts> -p 'test_*.py'` passed all 39 tests without skips.
The tests used synthetic fixtures; they did not rerun selected model inference,
access real mail or establish accuracy, production rights or deployment
readiness. The original source and previously retained private evidence were
not replaced.
