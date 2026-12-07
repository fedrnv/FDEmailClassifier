# FDEC-315 private wheel inspection

After the preliminary build, the task's inspection script checked the private
wheel's CPython 3.13 Linux tag, ZIP integrity, unique extension and typing marker.
It confirmed that the extension contains the three identity strings referenced
by the selected private guard and does not contain three named synthetic Python
fixture exports. The private inspection record binds hashes of the wheel and
extension; it does not disclose them in this public evidence. String presence
alone does not prove exact role enforcement or absence of every possible test
feature.

The retained CMake cache reported shared LoRA, AVX2 and the small physical CPU
microbatch enabled; shared test counters, Q8 K/V, CUDA, Metal and Vulkan were
disabled. These are recorded build settings, not proof of every executed native
kernel. The full public source inventory was checked after the build as recorded
in `private-wheel-preliminary-v1.md`. Separate provenance, installed-extension,
default-denial and per-role execution checks remain necessary. The wheel is a
private diagnostic artifact, not a released package or authority for real mail.
