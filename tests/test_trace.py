import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import psutil

from aftertrace.cli import demo, main, render, verdict
from aftertrace.recorder import Recorder, compact, record


def python(src):
    return [sys.executable, "-c", src]


def spawn(src, wait):
    return (
        f"import subprocess,time; subprocess.Popen({python(src)!r}); time.sleep({wait})"
    )


class Capture(unittest.TestCase):
    def test_reparent_and_late_grandchild(self):
        leaf = "import time; time.sleep(1.6)"
        child = "import time; time.sleep(0.7); " + spawn(leaf, 0.9)
        data = record(python(spawn(child, 0.4)), 0.035, 0.85)
        self.assertEqual([r["parent"] for r in data["rows"]], [None, 0, 1])
        self.assertGreater(data["rows"][2]["points"][0][0], data["exit"])
        self.assertEqual(verdict(data, True), 3)
        self.assertEqual(verdict(data, False), 0)

    def test_drained(self):
        data = record(python(spawn("import time; time.sleep(.65)", 0.35)), 0.03, 1.4)
        self.assertEqual([r["state"] for r in data["rows"]], ["ended", "ended"])
        self.assertEqual(verdict(data, True), 0)

    def test_exit_precedence(self):
        data = record(python("raise SystemExit(17)"), 0.05, 0.1)
        self.assertEqual(verdict(data, True), 17)

    def test_no_sensitive_fields(self):
        marker = "PRIVATE_CANARY_294810"
        with tempfile.TemporaryDirectory() as d:
            h, j = Path(d) / "view", Path(d) / "data"
            env = dict(os.environ, TEST_MARKER=marker)
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "aftertrace",
                    "-o",
                    str(h),
                    "--json",
                    str(j),
                    "--",
                    *python("import time;time.sleep(.25)"),
                    marker,
                ],
                check=True,
                env=env,
            )
            for x in (h, j):
                for value in (marker, sys.executable, str(Path.home()), d):
                    self.assertNotIn(value, x.read_text(encoding="utf8"))
            self.assertEqual(
                set(json.loads(j.read_text())["rows"][0]), {"state", "parent", "points"}
            )

    def test_existing_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "keep"
            p.write_text("keep")
            with self.assertRaises(SystemExit):
                main(["--demo", "-o", str(p)])
            self.assertEqual(p.read_text(), "keep")

    def test_reused_pid(self):
        r = Recorder()
        for birth in [1, 1, 2]:
            p = Mock(pid=14)
            p.create_time.return_value = birth
            r.add(p, None)
        self.assertEqual(len(r.rows), 2)

    def test_access_denied(self):
        p = Mock(pid=5)
        p.status.side_effect = psutil.AccessDenied(5)
        r = Recorder()
        r.add(p, None)
        r.sample(0.2)
        self.assertEqual(verdict(r.report(0.2, 0.2, 0), True), 4)
        self.assertEqual(r.rows[0]["state"], "unknown")

    def test_compaction(self):
        pts = [[i, i % 23, i % 41] for i in range(2049)]
        small = compact(pts)
        self.assertLess(len(small), 1100)
        self.assertEqual(small, sorted(small))
        for index in [0, -1]:
            self.assertEqual(small[index], pts[index])
        for k in [1, 2]:
            self.assertEqual(max(p[k] for p in small), max(p[k] for p in pts))

    def test_demo(self):
        html = render(demo())
        self.assertNotIn("__TRACE__", html)
        self.assertIn("default-src 'none'", html)
        self.assertEqual(verdict(demo(), True), 3)

    def test_invalid_args(self):
        for args in [
            ["--demo", "--interval", "nan"],
            ["--demo", "--grace", "-1"],
            ["--demo", "--", "echo"],
        ]:
            with self.assertRaises(SystemExit):
                main(args)
