---
slug: "linux-tcp-time-wait-eaddrnotavail-optimization"
date: 2026-07-23T10:11:53+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Does a large TIME_WAIT count explain EADDRNOTAVAIL?"
description: "A high TIME_WAIT count alone is insufficient reason to change kernel settings. Identify the failing operation first."
tags: ["Linux", "TCP", "Networking", "Latency"]
lastmod: 2026-12-19T18:15:00+09:00
---

A high TIME_WAIT count alone is insufficient reason to change kernel settings. Identify the failing operation first.

## Inspect the application network namespace

These Linux commands show a summary, sample sockets, the ephemeral port range and assigned addresses. The sample is deliberately truncated.

```bash
ss -s
ss -tan state time-wait | head
cat /proc/sys/net/ipv4/ip_local_port_range
ip -brief address
```

## Is a source address configured?

For a failed explicit bind, look for that address inside the application environment. A host IP need not exist inside a container.

For automatic allocation on connect, compare new connections to the same destination, pool usage and failure times. The port range alone is not a global connection ceiling.

Test connection reuse under comparable load in staging. Count new connections and errors alongside waiting sockets.

Further reading · [man7.org](https://man7.org/linux/man-pages/man7/ip.7.html)

Related guide · [Three observations before capturing network traffic](/en/p/linux-network-diagnostics-packet-analysis/)
