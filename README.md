# Aftertrace · Process tree recorder

**Your command finished. Did its processes?**

[**Try the interactive demo**](https://martin-rosende.github.io/aftertrace/) · [Catch a real survivor](#catch-a-real-survivor) · [See the benchmark](docs/measurement.md)

Select Worker 02 and jump to exit. The worker keeps using CPU for the next three seconds.

[![A worker keeps running after the tests finish. Aftertrace follows it into an offline CPU and memory replay.](docs/film.webp)](https://github.com/martin-rosende/aftertrace/releases/download/v0.1.0/Aftertrace.mp4)

[Watch the 32-second launch film with sound](https://github.com/martin-rosende/aftertrace/releases/download/v0.1.0/Aftertrace.mp4) · [Download the interactive demo](https://github.com/martin-rosende/aftertrace/releases/download/v0.1.0/replay.html)

Trace a command and its child processes, replay CPU and memory in an offline HTML timeline, and catch orphaned workers in CI. Python 3.10+ and one runtime dependency, psutil.

## Try it in a minute

Run the tagged release with [uv](https://docs.astral.sh/uv/) in an empty directory.

```sh
uvx --from git+https://github.com/martin-rosende/aftertrace.git@v0.1.0 aftertrace --demo
```

Or clone this repository and run these commands from its root.

```sh
uv run python -m aftertrace --verify
uv run python -m aftertrace --demo
```

The first command launches two self-ending fixtures and checks detection, argument privacy and report generation. It writes no reports.

Open **aftertrace.html** in a browser. Select Worker 02, jump to exit, then switch from CPU to memory. This example uses synthetic data. To install the CLI in your current Python environment, run `python -m pip install .`.

[![Tests](https://github.com/martin-rosende/aftertrace/actions/workflows/test.yml/badge.svg)](https://github.com/martin-rosende/aftertrace/actions/workflows/test.yml)

## Catch a real survivor

Run this self-ending example from a shell with Python on PATH. The parent waits 0.5 seconds. Its child sleeps for five seconds.

```sh
aftertrace --grace 1 --fail-on-survivor -o leak.html -- python -c "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c','import time; time.sleep(5)']); time.sleep(.5)"
```

Expect exit **3** if the worker was observed and is still alive after the one-second grace period. Aftertrace never kills it. In your own project, wrap a test suite or build command.

```sh
aftertrace --json run.json -o run.html -- npm test
aftertrace --fail-on-survivor --grace 5 -o ci.html -- python -m pytest
```

Use a new output path each time. On Windows, use the actual executable, for example `npm.cmd`. Only run commands you trust. Standard input, output and errors pass through normally.

## When to use it

A test runner can exit successfully while a browser worker keeps eating CPU. An AI coding agent can finish a task while its development server holds a port. Similar failures have been reported in [Codex](https://github.com/openai/codex/issues/15379), [Claude Code](https://github.com/anthropics/claude-code/issues/96625) and [VS Code](https://github.com/microsoft/vscode/issues/332746). Wrap the specific command you want to reproduce. Aftertrace cannot reconstruct a session that already ended.

For coding agents, copy [the skill](skills/aftertrace/SKILL.md) into your agent's skills directory under `aftertrace/SKILL.md` after installing the CLI.

## How it works

- A short startup burst targets 10 ms between samples for the first 300 ms. The normal interval is 100 ms. Set `--interval` in seconds. Actual timing depends on the system and tree size.
- The recorder follows each discovered process independently using PID and creation time. A child can outlive its parent and spawn another worker. Select its row to see the original parent.
- Once the root exits, sampling continues for up to `--grace` seconds (default 3) or until the tracked tree drains. Coral marks activity after the observed exit.
- Beyond 2,048 samples per row, each group of four interior samples keeps its CPU and memory peaks. The report retains endpoints. Compacted traces are unsuitable for computing averages.

**Measured limit.** On one macOS machine, a launcher that waited 80 ms after spawning a worker was caught in 10/10 runs with the startup burst and 0/10 without it. At 10 ms the burst caught only 4/10. [Reproduce the experiment](docs/measurement.md).

## CI and privacy

By default the CLI preserves the command's exit status. With `--fail-on-survivor`, a successful command returns 3 for observed survivors or 4 for incomplete access or a missing root sample. A failing command takes precedence. CLI usage and report errors return 2. A zero result cannot rule out missed processes. Intentional daemons can trigger a failure.

Reports contain elapsed times, row relationships, CPU, resident memory, states and exit status. They omit raw PIDs, executable names, arguments, file paths, environment variables and terminal output. There is no telemetry or remote dashboard. Resource patterns can still reveal details of your workload. Review reports before sharing. The wrapped command and your shell may log sensitive output independently.

## Development

```sh
uv run python -m unittest discover -s tests -v
uv run python -m tests.benchmark
```

If you find a missed worker, a minimal self-ending reproduction with your OS and interval helps most. Please leave private commands and logs out of issues.

If this helps you debug a test suite, star the repository to find it again when the next build hangs.

[MIT license](LICENSE)
