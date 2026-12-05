# FDEC-274: changed CPU backend for the private comparison

The first bounded series used the FDEC-272 generic CPU libraries and the
pinned native shim. After about six minutes its first F16 case had completed
three of sixteen outputs; the operator stopped it because of the unexpectedly
high runtime. The partial output remains private and is not a completed case.
The systemd launcher returned success despite the external stop, so the
controller briefly started the next Q8 case. Its output had no complete
records. The controller and that case were stopped and both partial files
preserved. Neither case is included in the replacement comparison.

The controller now requires the protected supervisor report and its output
hash after each unit instead of trusting the launcher exit alone. The new
series uses a separate root-private directory and new units. It keeps the
same protected artificial corpus, pinned shim implementation, limits and
strict parser, but links the independently hash-checked FDEC-267 llama.cpp
libraries. Their configuration enables AVX, AVX2, FMA, F16C, BMI2, CPU
repacking and OpenMP. All CPU features must be available, OpenMP is limited to
two threads and library identity and resolution are checked. A random-model
preflight precedes any selected-model run. The same changed backend is used
for every paired case; its numerical behavior cannot be assumed identical to
the generic production build or portable to processors missing these flags.

The separate `synthetic_rights_review` agent reviewed this change and found it
within the task's narrow private diagnostic scope when the initial attempt and
backend differences are disclosed and all six new cases use the same verified
backend and corpus. This finding is not model admission, permission to process
mail or an evaluation of general accuracy.
