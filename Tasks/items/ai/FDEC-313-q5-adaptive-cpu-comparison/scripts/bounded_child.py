#!/usr/bin/env python3
"""Run one bounded diagnostic child while retaining its private output.

This module does not authenticate commands, environments, inputs, a unit or
outputs. The caller must enforce those boundaries and durably record the
returned terminal status even when it is a failure or timeout.
wait4 covers the leader only; the caller must check the complete cgroup and
enforce an outer deadline, including a potentially blocked process spawn.
Completion first observed after the deadline is conservatively a timeout.
"""
import math
import os
import signal
import subprocess
import time


def terminate(child):
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except OSError:
        try:
            os.kill(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def run(command, environment, cwd, log, timeout, clock=time.monotonic, sleep=time.sleep):
    if (not isinstance(command, list) or not command or any(not isinstance(item, str) or not item for item in command)
            or not isinstance(environment, dict) or type(timeout) not in (int, float)
            or not math.isfinite(timeout) or not 0 < timeout <= 9000):
        raise ValueError('invalid bounded child request')
    started = clock()
    deadline = started + timeout
    fd = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as output:
        child = None
        reaped = False
        timed_out = False
        try:
            child = subprocess.Popen(command, cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
                                     stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
            while True:
                pid, status, usage = os.wait4(child.pid, os.WNOHANG)
                if pid:
                    reaped = True
                    timed_out = clock() > deadline
                    break
                remaining = deadline - clock()
                if remaining <= 0:
                    timed_out = True
                    terminate(child)
                    pid, status, usage = os.wait4(child.pid, 0)
                    reaped = True
                    break
                sleep(min(0.1, remaining))
        finally:
            try:
                if child is not None and not reaped:
                    terminate(child)
                    os.wait4(child.pid, 0)
            finally:
                output.flush()
                os.fsync(output.fileno())
        if pid != child.pid:
            raise RuntimeError('unexpected child process reaped')
        code = os.waitstatus_to_exitcode(status)
        child.returncode = code
        return {'outcome': 'timeout' if timed_out else 'success' if code == 0 else 'failure',
                'returncode': code, 'elapsed_seconds': max(0.0, clock() - started),
                'child_peak_rss_bytes': usage.ru_maxrss * 1024,
                'child_user_seconds': usage.ru_utime, 'child_system_seconds': usage.ru_stime}
