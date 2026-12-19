---
slug: "b-tree-index-architecture-optimization"
date: 2026-06-03T12:24:34+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "When a SQLite composite index removes a sorting step"
description: "Compare two plans that return the same five rows from a team activity log ordered by sequence number."
tags: ["SQLite", "SQL", "indexes"]
lastmod: 2026-12-19T18:15:00+09:00
---

Compare two plans that return the same five rows from a team activity log ordered by sequence number.

## Create 1,000 rows in memory

Run this with the Python 3 sqlite3 module. The second pass adds an index on team followed by seq. Plan wording varies by SQLite version.

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE events(team INTEGER, seq INTEGER, note TEXT)")
db.executemany("INSERT INTO events VALUES(?,?,?)",
               ((i % 10, i, "demo") for i in range(1000)))
q = "SELECT note FROM events WHERE team=? AND seq>=? ORDER BY seq"
def inspect():
    for row in db.execute("EXPLAIN QUERY PLAN " + q, (2, 950)):
        print(row[-1])
    print(len(db.execute(q, (2, 950)).fetchall()))
inspect()
db.execute("CREATE INDEX by_team ON events(team, seq)")
inspect()
```

```text
SCAN events
USE TEMP B-TREE FOR ORDER BY
5
SEARCH events USING INDEX by_team (team=? AND seq>?)
5
```

## Check row counts before comparing plans

The matching sequence numbers are 952, 962, 972, 982 and 992. Both passes should return five rows.

The initial scan uses a temporary B-tree for sorting. With the index, a single fixed team selects a range already ordered by seq.

Remove the team predicate and change both parameter tuples to (950,). Global sequence order now differs from index order. Check actual data distribution and write overhead before making performance claims.

Further reading · [www.sqlite.org](https://www.sqlite.org/eqp.html)

Related guide · [Choosing a PostgreSQL relation to prewarm after restart](/en/p/postgresql-pg-prewarm-cache-strategy/)
