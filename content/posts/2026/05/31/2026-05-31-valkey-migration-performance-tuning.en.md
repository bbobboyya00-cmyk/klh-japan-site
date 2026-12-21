---
title: "Valkey migration: why a faster median can hide slower requests"
slug: "valkey-migration-performance-tuning"
date: 2026-05-23T09:55:55+09:00
draft: false
image: ""
description: "Use 100 synthetic observations to distinguish p99 from the maximum before comparing Redis and Valkey."
categories: ["Backend Architecture"]
tags: ["Redis", "Latency"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/valkey/", "/tags/valkey/page/1/"]
---

A dashboard shows a lower median after migration, yet users report long pauses. Start by separating the slowest requests from the rest of the workload.

## Two slow requests out of 100

Run this example with Python 3. The inputs are invented milliseconds for a calculation exercise, not measurements of either server.

```python
from math import ceil
def percentile(values, p):
    ordered = sorted(values)
    return ordered[ceil(p * len(ordered)) - 1]

before = [3] * 100
after = [1] * 98 + [45, 80]
for sample in (before, after):
    print("p50", percentile(sample, .50),
          "p99", percentile(sample, .99), "max", max(sample))
```

```text
p50 3 p99 3 max 3
p50 1 p99 45 max 80
```

The 99th sorted observation is 45 ms. The last is 80 ms. Change 80 to 800 and this nearest-rank p99 stays the same. Change 45 to 1 and p99 falls to 1. If your graph differs, check its interpolation method and aggregation window.

## Make the comparison repeatable

1. Keep the key count, value sizes and read/write mix constant. Separate hits from misses. Track application time spent waiting for the database on misses.
2. Use the same client, connection count and pipeline depth. Keep warm-up samples separate.
3. Count timeouts and retries alongside successes. Excluding abandoned requests can make the successful sample look faster.

## Follow the slow interval

If only application latency rises, inspect pool wait time and miss handling. If direct requests also slow down, compare load and persistence events in the same interval. Repeat with one changed variable before assigning a cause.

## References

- [Valkey · Benchmarking tool](https://valkey.io/topics/benchmark/)
