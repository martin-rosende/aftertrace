"""Measure sampling blind spots using short-lived, self-ending children."""

import sys
import time

from aftertrace.recorder import record

for burst in (False, True):
    for delay in (0.01, 0.08, 0.25):
        hits = 0
        start = time.monotonic()
        for _ in range(10):
            command = [
                sys.executable,
                "-c",
                f'import subprocess,sys,time; subprocess.Popen([sys.executable,"-c","import time;time.sleep(.45)"]);time.sleep({delay})',
            ]
            trace = record(command, 0.1, 0.05, burst=burst)
            hits += any(r["state"] == "running" for r in trace["rows"][1:])
        print(burst, delay, hits, round(time.monotonic() - start, 2), flush=True)
