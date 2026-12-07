# FDEC-315 isolated wheel installation

The unit `fdec315-install-wheels-v1`, invocation
`d4d8a1c67f744559a54749ca11248e91`, completed with systemd `Result=success`
and `ExecMainStatus=0`; its peak memory was 153,239,552 bytes. It installed
the previously inspected private development wheel and the retained ordinary
optimized wheel into separate new Python 3.13 environments using offline,
dependency-free pip installation. The ordinary wheel was checked against its
previously published hash and the private wheel against the protected
inspection record. The unit had a 2 GiB limit, zero swap, a two-CPU quota,
private networking and restricted address families.

The installed-wheel checker ran with `python -I -B` in each environment. It
verified Python 3.13, the environment and module origins, byte equality of the
installed wrapper and native extension with their respective wheel entries,
the shared quantized entry point, and the absence of three named synthetic
Python exports. Both checks passed. This does not prove complete build
provenance, exact tuple enforcement, provider completion or absence of all
possible test features. No model was loaded or inference performed.
