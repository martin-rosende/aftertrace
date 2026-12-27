"""Only the numeric projection leaves this module. Hold Process handles across reparenting."""

import subprocess
import time

import psutil

MAX_POINTS = 2048


def compact(points):
    # Keep endpoints. Preserve both CPU and memory peaks in each interior bucket.
    result = points[:1]
    for i in range(1, len(points) - 1, 4):
        bucket = points[i : min(i + 4, len(points) - 1)]
        choices = {
            max(range(len(bucket)), key=lambda j: bucket[j][field] or 0)
            for field in (1, 2)
        }
        result.extend(bucket[j] for j in sorted(choices))
    return result + points[-1:]


class Recorder:
    def __init__(self):
        self.live = {}
        self.rows = []
        self.denied = False
        self.trimmed = False
        self.seen = set()

    def add(self, p, parent):
        key = (p.pid, p.create_time())
        if key in self.seen:
            return
        self.seen.add(key)
        index = len(self.rows)
        self.rows.append({"parent": parent, "points": [], "state": "running"})
        self.live[index] = (p, None)

    def sample(self, t):
        # A newly found child can itself have children on the very first tick.
        queue = list(self.live)
        for i in queue:
            p, prev = self.live[i]
            row = self.rows[i]
            try:
                if not p.is_running() or p.status() in (
                    psutil.STATUS_ZOMBIE,
                    psutil.STATUS_DEAD,
                ):
                    raise psutil.NoSuchProcess(p.pid)
                with p.oneshot():
                    times = p.cpu_times()
                    cpu = times.user + times.system
                    rss = p.memory_info().rss
                if not p.is_running():
                    raise psutil.NoSuchProcess(p.pid)
                pct = (
                    round(max(0, cpu - prev[1]) * 100 / (t - prev[0]), 2)
                    if prev and t > prev[0]
                    else None
                )
                row["state"] = "running"
                row["points"].append([round(t, 6), pct, rss])
                if len(row["points"]) > MAX_POINTS:
                    row["points"] = compact(row["points"])
                    self.trimmed = True
                self.live[i] = (p, (t, cpu))
                for child in p.children():
                    try:
                        before = len(self.rows)
                        self.add(child, i)
                        if len(self.rows) > before:
                            queue.append(before)
                    except psutil.NoSuchProcess:
                        continue
            except psutil.NoSuchProcess:
                row["state"] = "ended"
                del self.live[i]
            except psutil.AccessDenied:
                self.denied = True
                row["state"] = "unknown"

    def report(self, exit_at, end, code):
        return {
            "version": 1,
            "exit": round(exit_at, 6),
            "end": round(end, 6),
            "code": code,
            "rows": self.rows,
            "denied": self.denied,
            "compacted": self.trimmed,
        }


def record(command, interval, grace, *, burst=True):
    recorder = Recorder()
    start = time.monotonic()
    proc = subprocess.Popen(command)
    try:
        recorder.add(psutil.Process(proc.pid), None)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        recorder.denied = True
    exit_at = None
    while True:
        t = time.monotonic() - start
        if exit_at is None and proc.poll() is not None:
            exit_at = t
            recorder.live.pop(0, None)
            if recorder.rows:
                recorder.rows[0]["state"] = "ended"
        recorder.sample(t)
        if exit_at is not None:
            remaining = exit_at + grace - t
            if remaining <= 0 or not recorder.live:
                break
            time.sleep(min(interval, remaining))
        else:
            try:
                # Short launchers often disappear before the first normal tick.
                period = min(interval, 0.01) if burst and t < 0.3 else interval
                elapsed = time.monotonic() - start - t
                proc.wait(timeout=max(0.001, period - elapsed))
            except subprocess.TimeoutExpired:
                pass
    return recorder.report(exit_at, t, proc.returncode)
