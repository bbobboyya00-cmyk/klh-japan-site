---
slug: "linux-firewall-management-implementation-note"
date: 2026-06-06T18:07:48+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Why did a firewalld rule disappear after restart?"
description: "If a service disappears after restart, identify its zone and compare both configuration views before modifying anything."
tags: ["Linux", "Networking", "Access-Control"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/firewall/", "/tags/firewall/page/1/"]
---

If a service disappears after restart, identify its zone and compare both configuration views before modifying anything.

## Start with the receiving interface

These commands assume firewalld on Linux. Substitute the appropriate zone from the second command for public.

```bash
firewall-cmd --state
firewall-cmd --get-active-zones
firewall-cmd --zone=public --list-all
firewall-cmd --permanent --zone=public --list-all
```

## Which view contains the entry?

An entry present only in the normal listing may be runtime-only. A permanent-only entry may not yet be effective.

Even with matching entries, verify source-based zone selection and service definitions. Looking only at ports misses named services.

For a UFW-managed machine start with ufw status verbose. Identify the manager before making changes and arrange recovery access before any remote reload.

Further reading · [firewalld.org](https://firewalld.org/documentation/man-pages/firewall-cmd.html)

Related guide · [Trace reply traffic through an AWS network ACL and a Cisco ACL](/en/p/acl-packet-filtering-mechanics-cisco-aws/)
