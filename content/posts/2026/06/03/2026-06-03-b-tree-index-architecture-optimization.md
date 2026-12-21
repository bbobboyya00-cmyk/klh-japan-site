---
slug: "b-tree-index-architecture-optimization"
date: 2026-06-03T12:24:33+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "SQLite の複合インデックスで並べ替えが消える条件"
description: "チーム別の履歴を連番順に取り出す小さな表で、同じ 5 件を得るための検索手順を比較します。"
tags: ["Python", "SQLite", "SQL"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/indexes/", "/tags/indexes/page/1/"]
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

## 先頭列を固定しない場合も測る

上のコードの末尾に追加します。列名と条件はサンプル内の固定文字列で、入力値は引数で渡します。

```python
for where, args in [("team=? AND seq>=?", (2, 950)), ("seq>=?", (950,))]:
    sql = f"SELECT seq, note FROM events WHERE {where} ORDER BY seq"
    seqs = [row[0] for row in db.execute(sql, args)]
    print(len(seqs), seqs[:5])
    print([r[-1] for r in db.execute("EXPLAIN QUERY PLAN " + sql, args)])
```

Python 3.12.16、SQLite 3.55.0 での比較です。

| 条件 | 件数 | 先頭の5件 | 並べ替え用の一時 B-tree |
| --- | --- | --- | --- |
| チーム2だけ | 5 | 952, 962, 972, 982, 992 | なし |
| 全チーム | 50 | 950, 951, 952, 953, 954 | あり |

チームごとの範囲内では番号が昇順でも、次のチームに移ると番号が小さくなることがあります。全チームを対象にしたときに必要な順序は違います。2つの検索は返す行数も違うため、所要時間だけで索引の優劣を判断しません。

参考資料 · [www.sqlite.org](https://www.sqlite.org/eqp.html)

関連記事 · [PostgreSQL の再起動後にどの表を先読みするか](/p/postgresql-pg-prewarm-cache-strategy/)
