---
slug: "realtime-data-aggregation-redis-pipeline"
date: 2026-06-02T09:11:09+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "再配信で集計がずれる。Redis に書く前にイベント ID を確認する"
description: "同じ注文が再配信されると、加算だけの集計は増えすぎます。キャッシュ更新の前に、どの単位を 1 件と数えるか決めます。"
tags: ["Python", "SQLite", "SQL", "Redis"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/aggregation/", "/tags/aggregation/page/1/"]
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

## 再送と訂正を見分ける読み取りテスト

先ほどの DB を閉じる前に次を加えます。保存済みの金額を変えずに、同じ ID で値が違う場合を発見できます。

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

合計は11のままです。A の9が7を置き換える正式な訂正なら、期待する合計は9 + 4 = 13です。9を加算して20にしても、無視して11にしても一致しません。

ここでは差を観察しただけで更新は行っていません。並行処理でこの SELECT と INSERT を別々に実行すると、その間に状態が変わり得ます。本番では一意制約を維持し、訂正の採否と集計を同じトランザクションで扱うなど、書き込み時の競合も別に検証します。

参考資料 · [www.sqlite.org](https://www.sqlite.org/lang_conflict.html)

関連記事 · [残り1席に2回申し込むとどうなる？ SQL の更新件数で売り越しを防ぐ](/p/snaptix-high-concurrency-ticketing-backend/)
