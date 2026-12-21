---
slug: "b-tree-index-architecture-optimization"
date: 2026-06-03T12:24:34+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "When a SQLite composite index removes a sorting step"
description: "Compare two plans that return the same five rows from a team activity log ordered by sequence number."
tags: ["Python", "SQLite", "SQL"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/indexes/", "/tags/indexes/page/1/"]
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

## Measure the unfixed leading column

Append this after index creation. The SQL fragments are constants in the example. Filter values are supplied as parameters.

```python
for where, args in [("team=? AND seq>=?", (2, 950)), ("seq>=?", (950,))]:
    sql = f"SELECT seq, note FROM events WHERE {where} ORDER BY seq"
    seqs = [row[0] for row in db.execute(sql, args)]
    print(len(seqs), seqs[:5])
    print([r[-1] for r in db.execute("EXPLAIN QUERY PLAN " + sql, args)])
```

Observed with Python 3.12.16 and SQLite 3.55.0.

| Filter | Rows | First five sequence numbers | Temporary B-tree for ordering |
| --- | --- | --- | --- |
| Only team 2 | 5 | 952, 962, 972, 982, 992 | No |
| All teams | 50 | 950, 951, 952, 953, 954 | Yes |

Sequence numbers increase within one team but can drop at the next team boundary. Global ordering therefore needs different work. The queries also return different row counts, so comparing their elapsed times cannot isolate the benefit of the index.

Further reading · [www.sqlite.org](https://www.sqlite.org/eqp.html)

Related guide · [Choosing a PostgreSQL relation to prewarm after restart](/en/p/postgresql-pg-prewarm-cache-strategy/)
