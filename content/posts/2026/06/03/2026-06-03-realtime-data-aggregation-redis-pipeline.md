---
slug: "realtime-data-aggregation-redis-pipeline"
date: 2026-06-02T09:11:09+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "再配信で集計がずれる。Redis に書く前にイベント ID を確認する"
description: "同じ注文が再配信されると、加算だけの集計は増えすぎます。キャッシュ更新の前に、どの単位を 1 件と数えるか決めます。"
tags: ["Redis", "SQL", "aggregation"]
lastmod: 2026-12-19T18:15:00+09:00
---

同じ注文が再配信されると、加算だけの集計は増えすぎます。キャッシュ更新の前に、どの単位を 1 件と数えるか決めます。

## 3 回の配信と 2 件の注文

Python と SQLite のメモリ上で再現します。Redis への接続はありません。A と B は注文 ID で、最後の A は同じ内容の再送です。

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

## 18 と 11 の違い

最初は配信ごとの合計、次は一意な ID ごとの合計です。差額 7 は二度届いた A の分です。

最後の A を 9 に変えると、訂正まで無視されます。訂正がある場合は更新版を区別する規則や、相殺イベントの設計が必要です。

DB 確定後に Redis 更新が失敗する場合も別に試します。再試行時に増分を加え直す代わりに、確定した合計と更新版を照合できるようにします。

参考資料 · [www.sqlite.org](https://www.sqlite.org/lang_conflict.html)

関連記事 · [残り1席に2回申し込むとどうなる？ SQL の更新件数で売り越しを防ぐ](/p/snaptix-high-concurrency-ticketing-backend/)
