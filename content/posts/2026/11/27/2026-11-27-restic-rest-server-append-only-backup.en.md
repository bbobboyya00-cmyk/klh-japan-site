---
title: "Test a one-file restore from an append-only restic repository"
slug: "restic-rest-server-append-only-backup"
date: 2026-11-27T10:34:45+09:00
draft: false
image: ""
description: "Compare restored bytes with a known marker in a disposable test repository."
categories: ["Linux System Admin"]
tags: ["Backup"]
author: "K-Life Hack"
lastmod: 2026-12-19T06:00:00+09:00
aliases: ["/tags/restic/", "/tags/restic/page/1/"]
---

A successful backup tells you little about the path you will need during recovery. This walkthrough tests a read from an append-only rest-server repository.

## Create an identifiable snapshot

Use a dedicated initialized test repository. Configure the repository and password file first. Run the examples in the same shell, with credentials that permit backup and restore. These are example steps.
```sh
set -eu
work=$(mktemp -d)
mkdir "$work/source"
printf 'snapshot-A\n' > "$work/source/marker.txt"
restic backup --tag restore-probe "$work/source"
restic snapshots --tag restore-probe
```

Match the host, timestamp and source path. Assign the resulting ID to the shell variable `snapshot`. Selecting latest could pick up an unrelated job.

## Change the source and restore elsewhere

```sh
printf 'changed\n' > "$work/source/marker.txt"
restic restore "$snapshot" --target "$work/recovered"
printf 'snapshot-A\n' | cmp - "$work/recovered$work/source/marker.txt"
```

A silent cmp with exit status zero means the recovered bytes match the original marker. For a missing file, inspect `restic ls "$snapshot"` to locate the saved path under the recovery directory.

The test covers one file. Check append-only enforcement separately in the server settings and access controls. For database dumps, restore into an isolated instance and run integrity checks before relying on the backup.

[Restore documentation](https://restic.readthedocs.io/en/stable/050_restore.html) · [rest-server](https://github.com/restic/rest-server)
