---
slug: "fastapi-architecture-implementation-deep-dive"
date: 2026-05-28T10:04:17+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "FastAPI で 422 が返るとき、どの入力を確認するか"
description: "検証用の要求で一つだけ型を変え、エラー位置がパス、クエリ、本文のどれを指すか比べます。共有する例から入力値や個人情報は取り除きます。"
tags: ["Python", "HTTP", "JSON"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/fastapi/", "/tags/fastapi/page/1/"]
---

`POST /orders/7?size=1` に `{"units": 2}` を送ると、このアプリは合計の 2 を返します。注文番号、サイズ、個数のどれを間違えても応答は同じ 422 です。画面でどの欄にエラーを付けるかは、ステータスだけでは決められません。

## 正常なリクエストから1か所ずつ変える

次を `probe.py` として保存します。FastAPI 標準の入力検証を使い、`TestClient` から直接アプリを呼ぶため、待ち受けポートは不要です。

```python
from typing import Annotated
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

class Line(BaseModel):
    units: int = Field(ge=1)

app = FastAPI()

@app.post("/orders/{item}")
def order(item: int, line: Line, size: Annotated[int, Query(ge=1)]):
    return {"total": size * line.units}

with TestClient(app) as client:
    for item, size, units in [(7, 1, 2), ("x", 1, 2), (7, 0, 2),
                              (7, 1, 0), ("x", 0, 0)]:
        res = client.post(f"/orders/{item}", params={"size": size},
                          json={"units": units})
        fields = sorted(".".join(map(str, e["loc"]))
                        for e in res.json().get("detail", []))
        print(res.status_code, fields)
```

Python 3.12.16 で試した構成です。空のディレクトリで実行します。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install fastapi==0.115.12 pydantic==2.11.5 httpx==0.28.1
.venv/bin/python probe.py
```

## 5件の応答を比べる

`detail` の各要素から `loc` だけを抜き出し、比較用に並べ替えた結果です。

```text
200 []
422 ['path.item']
422 ['query.size']
422 ['body.units']
422 ['body.units', 'path.item', 'query.size']
```

- `path.item` なら URL の注文番号を確認します。`x` は整数に変換できません。
- `query.size` なら URL の `?size=0` を修正します。JSON を直してもこの制約には関係しません。
- `body.units` なら JSON 内の値を確認します。`ge=1` は 1 を含み、0 は含みません。

最後のケースで `detail[0]` しか表示しないと、利用者は修正と送信を何度も繰り返すことになります。フォームでは各 `loc` を対応する入力欄に割り当てます。

## この結果と違うとき

例外ハンドラーを差し替えている場合や、ゲートウェイが先に応答した場合は `detail` の形が違うことがあります。まず同じテストをアプリ単体で行い、経路を一つずつ戻します。実際の入力値や認証ヘッダーを記録せず、既知のフィールド名と件数だけを比較してください。

## 参考資料と次の手順

- [FastAPI · Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [FastAPI · Handling errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [Python の WSGI と ASGI を接続の寿命から比べる](/p/python-web-interface-cgi-wsgi-asgi/)
