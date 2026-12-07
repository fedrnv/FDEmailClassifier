# Installed technical Q5 wheel verification

At published code `f926c20`, an additional Linux CPython 3.13 wheel was built
solely for private technical testing. It enabled the shared CPU backend,
AVX2, the small CPU microbatch, synthetic fixtures and the pre-existing
root-private technical guard for a random Q5 model and synthetic adapters.
It is not a distributable or production wheel. The initial wheel build failed
because the private guard build requires `CARGO_TARGET_DIR` in the environment,
not only a command-line target directory. Supplying the same checked private
target in the environment corrected the setup and the build passed.

The wheel was installed offline into a new isolated environment. The test
runner checked that both the Python package and native extension were loaded
from that installed environment. A subsequent pinned launcher explicitly tied
each profile mask to its case name and saved both unittest logs and unit exit
codes. Nine sequential CPU units were configured with a 4 GiB memory limit,
zero swap, two CPUs, private networking and bounded time. All nine passed with
no skips:

- The security-only profile processed one invented input through Python,
  exact-input receipt binding and same-worker recheck. Invalid numeric options
  were rejected; a rollback attempt made the source fail closed, and a valid
  update restored operation.
- A forked child could not use an inherited active session, while the parent
  continued to work.
- Each of the seven nonempty role subsets started successfully; the cases
  alternated fixed and adaptive context settings and updated both observations.

The test inputs and logs are retained only in the task-owned VPS workspace.
An independent reviewer checked the launcher and runner against the local
source, the nine case/mask-bound logs and the nine zero exit codes; the reviewer
did not rerun inference. The launcher did not save an independent live-property
attestation or configure socket-family restrictions, so this evidence does not
claim either. The checked launcher and runner are
[installed-technical-cases.sh](../scripts/installed-technical-cases.sh) and
[installed_technical_runner.py](../scripts/installed_technical_runner.py).
The first logged repetition had `0644` log files inside `root:0700` directories.
The launcher was corrected to set the unit umask, the runner now creates each
log with exclusive `0600` permissions, and all nine cases were repeated. The
reviewer verified that the final logs and status file are regular `root:0600`
files and that all masks and exit codes match. Earlier logs were retained.
The random general-provider model was not used to claim classification quality;
profile startup is not a general-provider accuracy or security test. This
technical wheel deliberately embeds test-only authority and must not be used
for deployment. The ordinary and optimized installed wheels, which have no
technical guard entries, are described in
[quantized-wheel-progress-v1.md](quantized-wheel-progress-v1.md).

No selected trained weights, real or historical mail, CUDA, pruning, FDFiles
integration, external publication or production admission was involved.
Caller-controlled trusted status, time, durable rollback protection and
publication fencing remain separate requirements.
