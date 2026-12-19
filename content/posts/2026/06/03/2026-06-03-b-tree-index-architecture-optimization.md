---
slug: "b-tree-index-architecture-optimization"
date: 2026-06-03T12:24:33+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "SQLite の複合インデックスで並べ替えが消える条件"
description: "チーム別の履歴を連番順に取り出す小さな表で、同じ 5 件を得るための検索手順を比較します。"
tags: ["SQLite", "SQL", "indexes"]
lastmod: 2026-12-19T18:15:00+09:00
---

チーム別の履歴を連番順に取り出す小さな表で、同じ 5 件を得るための検索手順を比較します。

## メモリ上に 1,000 件を用意する

Python 3 の sqlite3 を使います。最初は索引なし、次は team と seq の順で索引を作ります。表示文言は SQLite の版によって異なります。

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

## 行数を確かめてから計画を読む

該当する番号は 952、962、972、982、992 です。両方とも 5 件であることを先に確認します。

最初の計画では表を走査して並べ替え用の一時 B-tree を使います。次の計画では team が一つに絞られ、その範囲内で seq が整列済みです。

次は WHERE から team の条件を外し、引数も (950,) に変えてください。複数チーム全体の連番順は索引内の順番と異なります。速度を断定する前に、実データの分布と更新コストも調べます。

参考資料 · [www.sqlite.org](https://www.sqlite.org/eqp.html)

関連記事 · [PostgreSQL の再起動後にどの表を先読みするか](/p/postgresql-pg-prewarm-cache-strategy/)
