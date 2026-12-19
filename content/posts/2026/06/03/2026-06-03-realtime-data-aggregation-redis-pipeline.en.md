---
slug: "realtime-data-aggregation-redis-pipeline"
date: 2026-06-02T09:11:09+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Prevent a replay from inflating totals before caching them in Redis"
description: "An additive counter can overstate revenue after message replay. Decide what constitutes one event before updating the cache."
tags: ["Redis", "SQL", "aggregation"]
lastmod: 2026-12-19T18:15:00+09:00
---

An additive counter can overstate revenue after message replay. Decide what constitutes one event before updating the cache.

## Three deliveries for two orders

Use Python with an in-memory SQLite database. No Redis connection is needed. A and B are order IDs. The last A is an exact replay.

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE events(id TEXT PRIMARY KEY, amount INTEGER)")
rows = [("A", 7), ("B", 4), ("A", 7)]
for row in rows:
    db.execute("INSERT INTO events VALUES(?,?) ON CONFLICT(id) DO NOTHING", row)
print(sum(n for _, n in rows))
print(db.execute("SELECT sum(amount) FROM events").fetchone()[0])
```

```text
18
11
```

## Why the totals are 18 and 11

The first sum counts deliveries. The second counts unique IDs. The gap of seven is the replayed A.

Change the last A to nine. A correction is now silently ignored. Handle amendments with explicit versions or compensating events.

Test a cache failure after the database commits. Reconcile the authoritative total and its version during recovery rather than blindly replaying increments.

Further reading · [www.sqlite.org](https://www.sqlite.org/lang_conflict.html)

Related guide · [One seat, two requests and a conditional SQL update](/en/p/snaptix-high-concurrency-ticketing-backend/)
