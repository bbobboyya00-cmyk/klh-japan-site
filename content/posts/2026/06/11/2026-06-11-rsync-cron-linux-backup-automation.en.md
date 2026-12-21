---
slug: "rsync-cron-linux-backup-automation"
date: 2026-06-11T10:16:07+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Why an rsync backup gains an extra directory"
description: "After editing a scheduled copy, an unexpected nested folder may come from a single trailing slash on the source."
tags: ["Cron", "Backup"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/rsync/", "/tags/rsync/page/1/"]
---

After editing a scheduled copy, an unexpected nested folder may come from a single trailing slash on the source.

## Compare two dry runs

Assume source contains report.txt and backup is an existing empty directory. The n flag prevents changes and i itemizes the plan.

```bash
rsync -ani ./source/ ./backup/
rsync -ani ./source ./backup/
```

## Choose by the restore path

Expect backup/report.txt in the first case and backup/source/report.txt in the second. Existing matches change the listing, so compare with an empty destination.

Before scheduling, substitute absolute paths and repeat the dry run as the job account. Verify any external volume is mounted at the intended path.

Synchronization alone cannot recover previous versions. Restore a sample to a separate location and check contents and ownership.

Further reading · [download.samba.org](https://download.samba.org/pub/rsync/rsync.1)

Related guide · [Why rclone check can pass with extra files at the destination](/en/p/rclone-gdrive-api-performance-optimization/)
