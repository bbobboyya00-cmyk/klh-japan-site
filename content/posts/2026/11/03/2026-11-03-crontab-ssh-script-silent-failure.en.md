---
title: "A cron script runs but cannot find its input file"
slug: "crontab-ssh-script-silent-failure"
date: "2026-11-03T11:00:52+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "Run the same absolute script path from two directories and compare the result."
categories: ["Linux System Admin"]
tags: ["Cron", "Linux"]
author: "K-Life Hack"
aliases: ["/tags/shell/", "/tags/shell/page/1/"]
---

An absolute path to a script selects the file to execute. A relative path inside that script, such as `./state.txt`, still starts from the working directory. An SSH session where you already changed into the project can hide the difference.

## Change only the working directory

This example ran in a Debian 13 shell. It explicitly chooses two directories instead of assuming a particular cron setup.

```sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
mkdir "$d/app"
echo ready > "$d/app/state.txt"
cat > "$d/app/job.sh" <<'SH'
if [ -r ./state.txt ]; then
    cat ./state.txt
else
    echo missing
fi
SH
(cd "$d/app" && sh "$d/app/job.sh")
(cd "$d" && sh "$d/app/job.sh")
```

```text
ready
missing
```

Both calls open the same job.sh. In the second call the relative input path resolves one directory higher.

## Choose a base directory

Within the example, the caller can set the base directory explicitly.

```sh
(cd "$d/app" && sh ./job.sh)
```

The parentheses keep the directory change inside a subshell. Replace `$d/app` with a persistent project directory for a real job. If inputs and outputs belong in separate locations, use two absolute paths in the job configuration.

## Identify the missing object

- For an input file, log `pwd` at startup and check readability from that directory.
- For a command, try the [PATH and exit code 127 experiment](/en/p/linux-crontab-schedule-troubleshooting/).
- For a missing output log, check which shell performed the redirection and whether it changed directories first.
