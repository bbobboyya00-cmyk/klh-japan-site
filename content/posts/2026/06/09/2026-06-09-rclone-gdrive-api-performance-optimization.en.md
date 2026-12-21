---
slug: "rclone-gdrive-api-performance-optimization"
date: 2026-06-09T10:06:48+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Why rclone check can pass with extra files at the destination"
description: "Coverage of source files and equality of two folders answer different backup questions. Use a small Google Drive test folder to distinguish them."
tags: ["Backup"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/rclone/", "/tags/rclone/page/1/"]
---

Coverage of source files and equality of two folders answer different backup questions. Use a small Google Drive test folder to distinguish them.

## Leave one destination-only file

Assume identical a.txt files and an extra old.txt at the destination. Replace remote with your configured name. These checks do not synchronize or delete files.

```bash
rclone check ./sample remote:sample --one-way
rclone check ./sample remote:sample
```

## Interpret the difference

The first check ignores old.txt. The second reports it. Retaining old versions may be intentional, so interpret the difference against your retention policy.

Without a common hash, equal sizes cannot prove equal contents. Consider --download on a small subset and budget for the transfer.

If an API limit interrupts the check, distinguish read errors from differences. Never infer deletion from an unread item.

Further reading · [rclone.org](https://rclone.org/commands/rclone_check/)

Related guide · [Test a one-file restore from an append-only restic repository](/en/p/restic-rest-server-append-only-backup/)
