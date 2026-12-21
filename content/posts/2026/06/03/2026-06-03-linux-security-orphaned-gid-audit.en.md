---
slug: "linux-security-orphaned-gid-audit"
date: 2026-06-02T17:02:38+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "A numeric group appears in ls output. Is the group really gone?"
description: "After migration, a file may display group 12345. Separate its stored identity from name resolution before changing ownership."
tags: ["Linux", "Permissions"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/gid/", "/tags/gid/page/1/"]
---

After migration, a file may display group 12345. Separate its stored identity from name resolution before changing ownership.

## Inspect a single file

With GNU stat, substitute the file path and then its numeric GID. The last command lists groups in the current process context.

```bash
stat -c 'gid=%g group=%G path=%n' ./sample
getent group 12345
id -G
```

## Compare the old and new hosts

A different name for the same number suggests different identity mappings. Reconcile both account directories before planning changes.

An empty getent result can reflect a directory outage or container-specific lookup settings. It does not establish that the identifier is orphaned.

Inventory shared storage and running services that use the GID. Avoid deleting or reusing the group number merely to change how a listing looks.

Further reading · [man7.org](https://man7.org/linux/man-pages/man1/getent.1.html)

Related guide · [Should you inspect chmod or chown? Read the file owner first](/en/p/linux-posix-permission-chown-chmod-management/)
