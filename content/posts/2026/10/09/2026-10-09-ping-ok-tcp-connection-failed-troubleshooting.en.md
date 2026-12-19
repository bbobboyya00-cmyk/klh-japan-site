---
slug: "ping-ok-tcp-connection-failed-troubleshooting"
date: 2026-10-09T10:46:33+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Ping works but HTTPS is slow: subtract the curl timings"
description: "A ping response cannot tell you how long an HTTPS request spent resolving a name, connecting or waiting for data. Split one request into intervals."
tags: ["Linux", "TCP", "HTTP"]
aliases: ["/p/network-protocols-request-lifecycle-analysis/", "/p/network-protocols-request-lifecycle-analysis/", "/p/network-protocols-request-lifecycle-analysis/", "/p/network-protocols-request-lifecycle-analysis/", "/p/network-protocols-request-lifecycle-analysis/"]
lastmod: 2026-12-19T18:15:00+09:00
---

A ping response cannot tell you how long an HTTPS request spent resolving a name, connecting or waiting for data. Split one request into intervals.

## Collect timings without saving the body

Substitute an authorized public test endpoint. Use a fresh connection without proxies or redirects and compare runs from the same client.

```bash
curl -sS -o /dev/null --max-time 10 \
  -w 'dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} first=%{time_starttransfer} status=%{http_code}\n' \
  https://example.com/
```

## Example values of 0.02, 0.06, 0.15 and 0.65 seconds

Each reading is cumulative. In this illustrative trace, DNS takes 0.02 seconds, connecting adds 0.04 and completing TLS adds 0.09.

The remaining delay to first byte is 0.50 seconds. It includes network time, so compare it with server-side duration before blaming application code.

Later timings may be zero after a failed connection. In that case skip subtraction and record the curl error and last completed stage.

Further reading · [curl.se](https://curl.se/docs/manpage.html)

Related guide · [Three observations before capturing network traffic](/en/p/linux-network-diagnostics-packet-analysis/)
