---
title: "MCP のツールが一つだけ見つからない。tools/list の続きを確認する"
slug: "mcp-agent-architecture-operational-notes"
date: 2026-10-19T10:10:18+09:00
draft: false
image: ""
description: "ツール一覧を最初の応答だけで確定する実装を、2 ページの模擬データで点検します。"
categories: ["Backend Architecture"]
tags: ["HTTP", "JSON"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/mcp/", "/tags/mcp/page/1/", "/tags/pagination/", "/tags/pagination/page/1/"]
---

同じ接続で lookup は選べるのに report が候補に出ない。まず、クライアントが受け取った一覧と、画面に表示した一覧を分けて調べます。ツールを実行する必要はありません。

## 応答をどこまで読んだか

MCP 2025-06-18 の tools/list では、応答の result に nextCursor があれば、その値を次のリクエストの params.cursor に渡せます。カーソルはサーバーから返されたまま使います。次の Python 3 の例は通信を行わず、result の部分だけを再現します。

```python
import json
pages = {
    None: {"tools": [{"name": "lookup"}], "nextCursor": "p2"},
    "p2": {"tools": [{"name": "report"}]}
}
cursor, seen, names = None, set(), []
while True:
    if cursor in seen:
        raise ValueError("repeated cursor")
    seen.add(cursor)
    result = pages[cursor]
    names.extend(t["name"] for t in result["tools"])
    cursor = result.get("nextCursor")
    if cursor is None:
        break
print(json.dumps(names))
```

```text
["lookup", "report"]
```

最初のページだけなら lookup しかありません。2 ページ目の辞書に "nextCursor": "p2" を加えると、同じページを再び読む直前に例外が出ます。実装では、毎回別の値が返る場合に備え、所要時間とページ数にも上限を設けます。

## 調査を分ける三つの観察点

- 最初の応答に続きがあるのに送信が 1 回だけなら、一覧取得ループを確認します。
- 受信した一覧に report があるなら、画面側の絞り込みとキャッシュ更新を確認します。
- 最後まで取得しても見つからなければ、接続先と利用者の権限が想定どおりかを確認します。

調査メモにはページ番号、件数、続きの有無を残せば、この例の問題を追えます。カーソルそのものやツールの引数は記録せずに済みます。

## 参考資料

- [MCP · Tools (2025-06-18)](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
