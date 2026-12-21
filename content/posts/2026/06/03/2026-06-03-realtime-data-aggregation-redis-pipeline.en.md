---
slug: "realtime-data-aggregation-redis-pipeline"
date: 2026-06-02T09:11:09+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Prevent a replay from inflating totals before caching them in Redis"
description: "An additive counter can overstate revenue after message replay. Decide what constitutes one event before updating the cache."
tags: ["Python", "SQLite", "SQL", "Redis"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/aggregation/", "/tags/aggregation/page/1/"]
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

## Inspect a replay and a correction without mutating totals

Append this before closing the same connection. It flags a changed amount under an existing key and leaves the ledger untouched.

```python
for incoming in [("A", 7), ("A", 9), ("C", 1)]:
    key, amount = incoming
    old = db.execute("SELECT amount FROM events WHERE id=?", (key,)).fetchone()
    state = "new" if old is None else "replay" if old[0] == amount else "conflict"
    print(key, amount, state)
```

```text
A 7 replay
A 9 conflict
C 1 new
```

The total remains 11. If 9 is an authorized replacement for 7 on order A, the expected total becomes 9 + 4 = 13. Neither adding 9 to make 20 nor ignoring it to keep 11 gives that answer.

This is a read-only diagnostic. A separate check followed by an insert can race another writer. Retain the uniqueness constraint and test concurrency separately, for example by deciding the correction and updating the aggregate in one transaction.

Further reading · [www.sqlite.org](https://www.sqlite.org/lang_conflict.html)

Related guide · [One seat, two requests and a conditional SQL update](/en/p/snaptix-high-concurrency-ticketing-backend/)
