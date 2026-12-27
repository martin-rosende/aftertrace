---
name: aftertrace
description: Diagnose a trusted command that leaves workers, dev servers or browser processes running. Record a local process tree and explain CPU and memory after exit.
---

Use the installed aftertrace CLI. Check that the user wants to run the command again and that it is safe to repeat. Prefer a short reproduction. Never rerun deployments, migrations or destructive commands for diagnosis.

1. Choose unused report paths in a private temporary directory. Do not pipe arguments through a shell. Run `aftertrace --grace 3 --json REPORT.json -o REPORT.html -- COMMAND ARG...` using the user's executable and arguments.
2. Read the JSON locally. Each row points to its parent's zero-based row index. Point values are elapsed seconds, CPU percent per core and resident bytes. Null CPU means the baseline was unavailable.
3. Report the root exit code, the observation window, and which rows were running at the last tick. Distinguish intentional background services from suspected leaks. Flag denied access, missing samples and compaction.
4. Give the user the path to the HTML replay. Do not upload reports, print command output containing secrets, or stop any workers. If the launcher was very short, explain that sampling can miss children.
