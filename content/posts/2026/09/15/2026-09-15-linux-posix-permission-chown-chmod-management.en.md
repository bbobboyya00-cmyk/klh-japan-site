---
slug: "linux-posix-permission-chown-chmod-management"
date: 2026-09-15T10:09:25+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Should you inspect chmod or chown? Read the file owner first"
description: "If edits work but replacement fails, inspect the parent directory. An editor that creates and renames a temporary file needs more than write permission on the existing file."
tags: ["Linux", "Permissions"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/chmod/", "/tags/chmod/page/1/", "/tags/chown/", "/tags/chown/page/1/", "/tags/linux-permissions/", "/tags/linux-permissions/page/1/"]
---

If edits work but replacement fails, inspect the parent directory. An editor that creates and renames a temporary file needs more than write permission on the existing file.

## Collect three facts without changing permissions

Run these on a GNU/Linux test file as the affected user.

```bash
id
stat -c '%U %G %A %n' . ./report.txt
namei -l ./report.txt
```

Compare active groups, owner and mode, then each path component. A running session may lack a group that was added after login.

## Example: mode 0644 under a directory with mode 0750

The file provides a read bit for others. But a user outside the directory owner and group classes lacks search permission on that parent, assuming ordinary mode bits alone. Editing the file mode cannot fix traversal.

Use chown to correct owner or group assignment and chmod to change allowed operations. Check effective ACLs where present. Record original settings and required access before any change. Avoid recursive changes.

## Further reading

- [man7.org · chmod.1](https://man7.org/linux/man-pages/man1/chmod.1.html)
- [Reading s, S, t and T in Linux directory permissions](/en/p/linux-special-permissions-architecture-audit/)
