---
slug: "bgp-session-troubleshooting-fsm-analysis"
date: 2026-06-04T14:24:45+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "BGP is Established but the route is missing"
description: "A session can be up without installing the desired route. Follow one prefix across the control plane and routing table."
tags: ["Networking"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/bgp/", "/tags/bgp/page/1/", "/tags/routing/", "/tags/routing/page/1/"]
---

A session can be up without installing the desired route. Follow one prefix across the control plane and routing table.

## Three views in FRRouting

Use vtysh in the intended VRF and IPv4 unicast context. Narrow large routing tables to the prefix being investigated.

```text
show bgp summary
show bgp ipv4 unicast summary
show ip route
```

## A count is only a starting point

For a session stuck in Active, verify peer address, source and TCP reachability. Missing ping replies alone do not prove a missing route.

With an established session and zero accepted prefixes, check address-family activation, peer advertisements and import policy.

For a received prefix, inspect next-hop reachability and selection flags, then compare competing routes from other protocols. These observations require no session reset.

Further reading · [docs.frrouting.org](https://docs.frrouting.org/en/latest/bgp.html)

Related guide · [Trace a missing return path across a transit gateway](/en/p/multi-cloud-bgp-transit-gateway/)
