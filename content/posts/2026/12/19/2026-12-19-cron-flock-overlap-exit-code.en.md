---
title: "Testing overlapping cron jobs with flock and exit code 75"
slug: "cron-flock-overlap-exit-code"
date: "2026-12-19T07:00:00+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "Reproduce a lock conflict and a successful retry in one shell script without waiting for cron."
categories: ["Linux System Admin"]
tags: ["Cron", "Linux", "Process"]
author: "K-Life Hack"
aliases: ["/tags/flock/", "/tags/flock/page/1/"]
---

A five-minute schedule can overlap an eight-minute build. Skipping a run may be fine for a job that regenerates the latest state. If each run represents separate work, queue it instead.

## Force a conflict without a race

Save this as lock.sh and run `sh lock.sh`. In a Debian 13 test with util-linux 2.41.5, the first call ran while a subshell held a lock through file descriptor 9. The second call ran after that subshell exited.

```sh
set -eu
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
lock="$dir/run.lock"
try_job() {
    rc=0
    flock -n -E 75 "$lock" sh -c 'echo run' || rc=$?
    printf 'exit=%s\n' "$rc"
}
(
    flock -x 9
    try_job
) 9>"$lock"
try_job
```

```text
exit=75
run
exit=0
```

The first invocation did not wait because of `-n`. We chose 75 for a conflict with `-E 75`. There is no run marker until the second invocation. The file still exists at that point, but the lock has been released.

## Use a stable path in production

The experiment creates a private temporary directory. For scheduled work, every invocation must open the same file. This example assumes the job owner can write to a dedicated run directory.

```text
*/5 * * * * /usr/bin/flock -n -E 75 /home/k/run/build.lock /home/k/bin/build
```

Do not delete the file to clear contention. Another invocation could create a different file and acquire a separate lock while the first job is still active. Route manual runs through the same wrapper.

## When 75 is ambiguous

The command itself could return 75. Record a start marker inside the command and compare it with the exit status. Test the actual filesystem if several hosts share storage. The local demonstration does not establish cross-host locking behavior.

[Diagnose a missing command](/en/p/linux-crontab-schedule-troubleshooting/)

[flock(1) · util-linux](https://man7.org/linux/man-pages/man1/flock.1.html)
