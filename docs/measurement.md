# How often does a short launcher escape observation?

Run `uv run python -m tests.benchmark` from the checkout. The fixture starts a Python parent, which spawns a child that sleeps for 450 ms. After spawning, the parent waits for a controlled delay and exits. A hit means a descendant was still observed running at the end of a 50 ms grace period. Each case runs ten times.

On macOS, Python 3.13 and psutil 7.2.2, the fixed 100 ms schedule observed 0, 0 and 10 survivors for 10, 80 and 250 ms delays respectively. With a 10 ms startup burst it observed 4, 10 and 10. Timings include interpreter startup and scheduling noise. These are small, sequential synthetic trials, not population accuracy estimates.

The startup burst increases system calls. A process that starts and detaches entirely between two observations can still disappear from the tree. A worker launched later by an already running process does not benefit from the initial burst. The recorder samples processes sequentially, so a row can be observed slightly later than the tick timestamp. CPU is a delta between samples and can exceed 100% on multiple cores. RSS can include shared pages.

For an independent integration check, run `uv run python -m unittest tests.test_trace.Capture.test_reparent_and_late_grandchild`. A worker launches a grandchild after the root is gone. The assertion checks both parent links and the first grandchild timestamp.
