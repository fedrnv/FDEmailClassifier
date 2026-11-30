# Original-host checkpoint and adapter integrity

## Additional private checkpoint inspection

On the original workstation, the unchanged producer checkout and its authenticated `Handoff.authorize("actual-training")` were used with Python 3.12.3, NumPy 2.5.5 and safetensors 0.8.0 installed from the previously audited offline Linux wheelhouse. The producer's `mlx_return_training.evaluation` authenticated the evaluation receipt, its protected files and handoff binding. Using the protected consent authority, the producer's `checkpoints.load` authenticated and decoded the native checkpoint and confirmed that its recorded step and optimizer step equal the configured final step. The producer's `mlx_export_adapter.tensors` conversion was then compared with the returned safetensors adapter: tensor names and every array matched exactly.

These are partial integrity checks. They do not establish that the current private training and evaluation inputs pass admission, do not numerically compare the trained model across frameworks, and do not verify GGUF conversion or runtime. They do not override the original receiver's platform restriction, accept the returned model for release, or authorize public distribution. A separately qualified receiver and the remaining acceptance checks are still required.
