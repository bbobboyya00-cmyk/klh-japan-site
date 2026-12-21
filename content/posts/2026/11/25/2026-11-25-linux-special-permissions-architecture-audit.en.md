---
slug: "linux-special-permissions-architecture-audit"
date: 2026-11-25T10:27:01+09:00
draft: false
aliases: ["/p/linux-special-permissions-setuid-setgid-stickybit/"]
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Reading s, S, t and T in Linux directory permissions"
description: "An uppercase S in a directory listing combines two pieces of information. Inspect the special bit and search permission independently without changing files."
tags: ["Linux", "Permissions"]
lastmod: 2026-12-19T18:15:00+09:00
---

An uppercase S in a directory listing combines two pieces of information. Inspect the special bit and search permission independently without changing files.

## Render five modes with Python

The directory type supplied to Python 3 explains the initial d. No filesystem operations are involved.

```python
import stat
for mode in (0o0755, 0o2755, 0o2644, 0o1777, 0o1776):
    print(oct(mode), stat.filemode(stat.S_IFDIR | mode))
```

```text
0o755 drwxr-xr-x
0o2755 drwxr-sr-x
0o2644 drw-r-Sr--
0o1777 drwxrwxrwt
0o1776 drwxrwxrwT
```

## Compare positions

Both 2755 and 2644 have setgid. The group search bit makes the former show s. Its absence makes the latter show S. Uppercase still indicates a special bit.

Only the last bit changes between 1777 and 1776. Together with the sticky bit, the search bit for others determines t versus T.

For visible names that cannot be opened, inspect search access along the parent path and any ACLs. Sticky restrictions mainly concern deletion and renaming, so diagnose reading separately.

Further reading · [man7.org](https://man7.org/linux/man-pages/man1/chmod.1.html)

Related guide · [Should you inspect chmod or chown? Read the file owner first](/en/p/linux-posix-permission-chown-chmod-management/)
