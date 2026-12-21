---
title: "Why umask 0033 creates a 0644 file"
slug: "linux-posix-file-permissions-umask-analysis"
date: "2026-09-21T10:10:15+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "Compare four masks for files and directories and see where arithmetic subtraction gives the wrong answer."
categories: ["Linux System Admin"]
tags: ["Linux", "Permissions"]
author: "K-Life Hack"
aliases: ["/tags/umask/", "/tags/umask/page/1/"]
---

Subtracting 0033 from 0666 gives 0633. In the test below the file has mode 0644. A creation mask clears specific bits in the requested mode, so a bit that was never requested cannot be taken away twice.

## Run four cases in a temporary directory

This ran on Debian 13. The columns are the mask, the file mode and the directory mode. Each change happens inside a subshell, leaving the calling shell unchanged.

```sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
for m in 0022 0027 0077 0033; do
    (
        umask "$m"
        : > "f-$m"
        mkdir "d-$m"
        printf '%s ' "$m"
        stat -c %a "f-$m" "d-$m" | paste -sd ' '
    )
done
```

```text
0022 644 755
0027 640 750
0077 600 700
0033 644 744
```

The final 3 in 0033 removes write and execute permission. The file already lacks the execute bit. The directory requested both bits, so it loses both.

| Object | Requested | Allowed bits | Result |
| --- | --- | --- | --- |
| File | 0666 | 0744 | 0644 |
| Directory | 0777 | 0744 | 0744 |

## Why a readable file may still be inaccessible

A directory with mode 0744 lacks search permission for the group and others. They may see entry names but cannot traverse that directory to open a file. Check each parent before changing the file itself.

If the result differs, check the parent for a default ACL and the application for a more restrictive request such as 0600. Use a fresh file for each test. Appending to an existing file does not repeat the creation step.

[umask(2) · Linux](https://man7.org/linux/man-pages/man2/umask.2.html)
