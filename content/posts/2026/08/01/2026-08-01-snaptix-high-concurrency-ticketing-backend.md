---
title: "残り1席に2回申し込むとどうなる？ SQL の更新件数で売り越しを防ぐ"
slug: "snaptix-high-concurrency-ticketing-backend"
date: 2026-08-01T10:09:03+09:00
draft: false
image: ""
description: "SQLite と Python で条件付き UPDATE の有無を比較します。"
categories: ["Backend Architecture"]
tags: ["Python", "SQLite", "SQL", "Database"]
author: "K-Life Hack"
lastmod: 2026-12-19T06:00:00+09:00
---

残席数を画面で確認してから購入ボタンを押すまでに、別の人が最後の1席を購入することがあります。予約を受け付ける側は、画面に表示した値を根拠にできません。

## 最小の例で差を確かめる

Python 3.12.16 とインメモリの SQLite で、同じ席種に2回続けて更新をかけました。各試行の前に残数を1に戻します。外部の予約サービスには接続しません。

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

角括弧内はそれぞれの更新件数、最後の数字は残席数です。無条件の更新は2回とも成功して残数がマイナスになります。条件を付けると、2回目は SQL エラーにならずに更新件数が 0 になります。例外が出なかったという理由だけで予約完了を返すと、ここで誤受付が起きます。

## 実装で分けて考えること

1. 更新件数が1のときだけ予約行を作り、同じトランザクションで確定します。予約行の作成に失敗したら残席の更新も取り消します。
2. 更新件数が0の原因には、売り切れのほかに席種 ID の誤りもあります。表示メッセージを分ける場合は ID の存在を確認します。
3. 決済後に通信が途切れた場合は、同じ申込 ID に対して前回の結果を返せるよう、一意制約と結果の保存を組み合わせます。

この例は逐次実行です。並行接続時のロック待ち、Redis と本体 DB の同期、処理性能は測っていません。次の試験では別々の接続から同時に申請し、残数と確定予約数の両方を照合します。

[SQLite UPDATE](https://www.sqlite.org/lang_update.html) · [Python sqlite3.Cursor.rowcount](https://docs.python.org/3/library/sqlite3.html#sqlite3.Cursor.rowcount)
