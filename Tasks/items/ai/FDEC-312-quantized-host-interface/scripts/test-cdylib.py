"""Exercise the external release cdylib in an origin process, fork and exec."""
import ctypes
import os
import signal
import subprocess
import sys
import time

lib = ctypes.CDLL(sys.argv[1])
probe = lib.fdec312_origin_probe
probe.restype = ctypes.c_int
if probe() != 1:
    raise RuntimeError("origin process could not initialize the host")
if len(sys.argv) > 2:
    raise SystemExit(0)
pid = os.fork()
if pid == 0:
    os._exit(0 if probe() == 0 else 1)
deadline = time.monotonic() + 10
while True:
    waited, status = os.waitpid(pid, os.WNOHANG)
    if waited:
        if os.waitstatus_to_exitcode(status) != 0:
            raise RuntimeError("forked child was not denied")
        break
    if time.monotonic() >= deadline:
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)
        raise RuntimeError("forked cdylib probe timed out")
    time.sleep(0.01)
subprocess.run([sys.executable, "-I", __file__, sys.argv[1], "exec-child"], check=True, timeout=30)
print("external cdylib origin, fork denial and exec: PASS")
