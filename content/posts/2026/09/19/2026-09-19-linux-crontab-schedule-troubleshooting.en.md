---
title: "Why a scheduled command exits with status 127"
slug: "linux-crontab-schedule-troubleshooting"
date: 2026-09-19T10:13:00+09:00
draft: false
image: ""
description: "Compare two search paths without editing a live crontab."
categories: ["Linux System Admin"]
tags: ["Cron", "Linux", "Process"]
author: "K-Life Hack"
lastmod: 2026-12-19T06:00:00+09:00
aliases: ["/tags/path/", "/tags/path/page/1/"]
---

If the log says `command not found`, the shell has already started. Changing the schedule will do little to help it locate the executable.

## Isolate the search path

Run this as a separate shell script. In a Debian 13 test environment the two invocations produced the output below. This simulates a reduced environment with `env -i`. It does not start a cron daemon.

```sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
mkdir "$d/bin"
printf '%s\n' '#!/bin/sh' 'echo built' > "$d/bin/build-note"
chmod 700 "$d/bin/build-note"
for p in /usr/bin:/bin "$d/bin:/usr/bin:/bin"; do
    rc=0
    env -i PATH="$p" /bin/sh -c 'build-note' 2>"$d/error" || rc=$?
    echo "exit=$rc"
    cat "$d/error"
done
```

```text
exit=127
/bin/sh: 1: build-note: not found
built
exit=0
```

The file and its permissions stay the same. Only the second shell searches the temporary bin directory. The first returns 127 and the second prints the marker and returns zero.

## Apply the result

A user crontab entry for 03:15 daily might read as follows. Substitute your own paths and verify the log directory is writable by the job owner.

```text
15 3 * * * /home/k/bin/build-note >> /home/k/build-note.log 2>&1
```

- Another 127 inside the script points to a child command. Inspect its search path too.
- No launch record calls for checking the schedule and the account. The system file /etc/crontab requires a username after the five time fields.
- A missing input file can indicate a different working directory. PATH only helps locate executables.

[Debian crontab(5)](https://manpages.debian.org/trixie/cron/crontab.5.en.html) · [SSH versus scheduled execution](/en/p/crontab-ssh-script-silent-failure/)
