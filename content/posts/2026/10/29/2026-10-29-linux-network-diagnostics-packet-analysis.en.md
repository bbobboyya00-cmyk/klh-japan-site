---
slug: "linux-network-diagnostics-packet-analysis"
date: 2026-10-29T10:51:10+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Three observations before capturing network traffic"
description: "Start a latency investigation with a time window, host and interface. Several useful observations require no packet payloads."
tags: ["Linux", "TCP", "Networking", "Latency"]
lastmod: 2026-12-19T18:15:00+09:00
---

Start a latency investigation with a time window, host and interface. Several useful observations require no packet payloads.

## Compare Linux snapshots

Run these iproute2 commands on the same host at baseline and during the incident. Keep container and host network namespaces separate.

```bash
ip -s link show
ss -s
ss -ltn
```

## Convert counters into differences

If the RX dropped counter rises from 120 to 125, the interval delta is five. Discard intervals spanning a reset or interface recreation.

Record packet volume over the same interval. An interface delta cannot identify the affected application by itself. Compare socket totals and listener presence.

A missing listener points toward service history. If delays start after connection, inspect application timing. Account for clock offsets before correlating machines.

Further reading · [man7.org](https://man7.org/linux/man-pages/man8/ss.8.html)

Related guide · [Ping works but HTTPS is slow: subtract the curl timings](/en/p/ping-ok-tcp-connection-failed-troubleshooting/)
