---
slug: "linux-nohup-sighup-process-persistence"
date: 2026-10-01T10:14:29+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Find the output of a job started with nohup"
description: "Check stdout and stderr separately before disconnecting. Backgrounding with & does not provide restart supervision if the process exits."
tags: ["Linux", "Logging", "Process"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/nohup/", "/tags/nohup/page/1/", "/tags/sighup/", "/tags/sighup/page/1/", "/tags/linux-process/", "/tags/linux-process/page/1/"]
---

If `nohup.out` is missing, look at the order of `>` and `2>&1` in the launch command. GNU nohup treats an output descriptor already pointing to a file differently from one attached to a terminal.

## Use a process that writes exactly two lines

This run used Bash 5.2.37 and GNU coreutils 9.7. Save this as `logs.sh` and run `bash logs.sh`. It changes directories, so keep it out of your interactive shell.

```bash
set -eu
d=$(mktemp -d)
cd "$d"
nohup sh -c 'echo out; echo err >&2' </dev/null >both.log 2>&1 &
first=$!
wait "$first"
( nohup sh -c 'echo out; echo err >&2' </dev/null 2>&1 >only.log ) >original.log
for f in both.log only.log original.log; do
    echo "[$f]"
    cat "$f"
done
```

The first job runs in the background. The script waits for it to finish before reading. For the second job the outer parentheses route the original stdout to a separate file, making the destination visible.

```text
[both.log]
out
err
[only.log]
out
[original.log]
err
```

## Where stderr diverged

| Redirection order | Original target when `2>&1` runs | Where stderr lands |
| --- | --- | --- |
| `>both.log 2>&1` | both.log | both.log |
| `2>&1 >only.log` | original.log | original.log |

`2>&1` copies the current destination of stdout. A later redirect of stdout does not move the copy. When a descriptor still points to a terminal, nohup can also change it. This experiment deliberately used files to isolate shell ordering.

## Before rerunning a real job

For a process you own on Linux, substitute its PID in `readlink /proc/PID/fd/1` and `readlink /proc/PID/fd/2`. A pipe points you toward a log collector. A filename ending in `(deleted)` may indicate a writer that kept the old file open through rotation.

A single `>` truncates an existing log. Preserve the current evidence before restarting and consider `>>` for append behavior. Nohup provides no restart supervision.

## References and next steps

- [Bash · REDIRECTION](https://man7.org/linux/man-pages/man1/bash.1.html)
- [GNU coreutils · nohup](https://man7.org/linux/man-pages/man1/nohup.1.html)
- [A cron script runs but cannot find its input file](/en/p/crontab-ssh-script-silent-failure/)
