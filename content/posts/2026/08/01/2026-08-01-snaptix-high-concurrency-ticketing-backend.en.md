---
title: "One seat, two requests and a conditional SQL update"
slug: "snaptix-high-concurrency-ticketing-backend"
date: 2026-08-01T10:09:05+09:00
draft: false
image: ""
description: "Use Python and SQLite to see why a successful statement can still mean no reservation."
categories: ["Backend Architecture"]
tags: ["Python", "SQLite", "SQL", "Database"]
author: "K-Life Hack"
lastmod: 2026-12-19T06:00:00+09:00
---

A seat shown as available can disappear before the buyer submits the form. Check availability at the point where the database changes.

## Compare the affected rows

This example ran on Python 3.12.16 with an in-memory SQLite database. Each trial resets the counter to one, then issues two sequential requests.

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE seats (id INTEGER PRIMARY KEY, left_n INTEGER)")
db.execute("INSERT INTO seats VALUES (1, 1)")
for guarded in (False, True):
    db.execute("UPDATE seats SET left_n=1 WHERE id=1")
    sql = "UPDATE seats SET left_n=left_n-1 WHERE id=1"
    if guarded:
        sql += " AND left_n>0"
    counts = [db.execute(sql).rowcount for _ in range(2)]
    remaining = db.execute("SELECT left_n FROM seats WHERE id=1").fetchone()[0]
    print(guarded, counts, remaining)
```

```text
False [1, 1] -1
True [1, 0] 0
```

The list contains the affected row counts. The final number is the remaining inventory. Without a guard both updates modify a row. With the guard the second statement completes normally but affects zero rows. An exception handler alone would miss that outcome.

## Turn the result into a booking decision

1. Insert a reservation only if the update affected one row. Commit both changes together. Roll back the decrement if the insert fails.
2. Zero rows can also mean the seat ID was invalid. Check existence separately if your interface distinguishes a missing event from a sold-out event.
3. If a connection drops after payment, a retry must be able to retrieve the original result. Store it against a unique request ID.

This sequential test isolates the predicate. It does not measure concurrent locking, Redis synchronization or throughput. For a concurrency test, use independent connections and compare confirmed reservations with remaining inventory after both transactions finish.

[SQLite UPDATE](https://www.sqlite.org/lang_update.html) · [Python rowcount](https://docs.python.org/3/library/sqlite3.html#sqlite3.Cursor.rowcount)
