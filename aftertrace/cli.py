import argparse
import json
import math
import sys
from pathlib import Path

from .recorder import record


def demo():
    def row(parent, first, last, base, state):
        return {
            "parent": parent,
            "state": state,
            "points": [
                [
                    i / 20,
                    round(base * (1 + 0.45 * math.sin(i / 4) + 0.12 * math.cos(i)), 1),
                    int((16 + base + i / 4) * 1048576),
                ]
                for i in range(first, last + 1)
            ],
        }

    return {
        "version": 1,
        "exit": 2,
        "end": 5,
        "code": 0,
        "denied": False,
        "compacted": False,
        "demo": True,
        "rows": [
            row(None, 0, 40, 9, "ended"),
            row(0, 5, 32, 31, "ended"),
            row(0, 12, 100, 58, "running"),
        ],
    }


def render(data):
    template = Path(__file__).with_name("view.html").read_text(encoding="utf8")
    return template.replace(
        "__TRACE__", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    )


def verdict(data, strict):
    if data["code"]:
        return data["code"] if data["code"] > 0 else 128 - data["code"]
    if strict:
        if any(r["state"] == "running" for r in data["rows"][1:]):
            return 3
        if data["denied"] or not data["rows"] or not data["rows"][0]["points"]:
            return 4
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Replay descendants of a trusted command. Use -- before the command."
    )
    parser.add_argument(
        "--demo", action="store_true", help="write a synthetic five-second trace"
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=0.1,
        help="seconds between samples (default 0.1)",
    )
    parser.add_argument(
        "--grace",
        type=float,
        default=3,
        help="seconds to observe survivors (default 3)",
    )
    parser.add_argument(
        "--fail-on-survivor",
        action="store_true",
        help="return 3 for survivors, 4 for incomplete access",
    )
    parser.add_argument("-o", "--output", type=Path, default=Path("aftertrace.html"))
    parser.add_argument("--json", type=Path, help="also save a machine-readable trace")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    cmd = args.command
    if cmd[:1] == ["--"]:
        cmd = cmd[1:]
    if bool(cmd) == args.demo:
        parser.error("choose --demo or a command")
    if not 0.01 <= args.interval <= 60 or not 0 <= args.grace <= 3600:
        parser.error("interval 0.01–60, grace 0–3600")
    paths = [args.output] + ([args.json] if args.json else [])
    if len({p.resolve() for p in paths}) != len(paths) or any(
        p.exists() or p.is_symlink() or not p.parent.is_dir() for p in paths
    ):
        parser.error("choose distinct, unused output paths in existing folders")
    try:
        data = demo() if args.demo else record(cmd, args.interval, args.grace)
    except OSError:
        parser.error("could not start or observe the command")
    try:
        for path in paths:
            with path.open("x", encoding="utf8") as f:
                f.write(render(data) if path == args.output else json.dumps(data))
    except OSError:
        parser.error("could not write report")
    count = sum(r["state"] == "running" for r in data["rows"][1:])
    print(
        f"Aftertrace | exit {data['code']} | {count} still running | {data['end']:.2f}s sampled",
        file=sys.stderr,
    )
    return verdict(data, args.fail_on_survivor)
