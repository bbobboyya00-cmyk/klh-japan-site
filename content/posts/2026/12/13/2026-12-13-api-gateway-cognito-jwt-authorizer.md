---
slug: "api-gateway-cognito-jwt-authorizer"
date: 2026-12-13T10:10:05+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "API Gateway の JWT 認証で GET だけが通る場合"
description: "同じアクセストークンで一覧を取得できても、注文を登録できるとは限りません。HTTP API のルートごとに必要なスコープを見直します。"
tags: ["API-Gateway", "JWT", "AWS", "Authentication"]
lastmod: 2026-12-19T18:15:00+09:00
---

同じアクセストークンで一覧を取得できても、注文を登録できるとは限りません。HTTP API のルートごとに必要なスコープを見直します。

## 二つのルートを表にする

以下は設計例です。実際のステージに反映済みの設定を読み取り、メソッド、パス、認証方式、必要なスコープを並べます。

```text
GET /orders     orders:read
POST /orders    orders:write
```

## どの判定が失敗したか

トークンに orders:read しかなければ、一覧だけが許可されるのは意図した挙動です。書き込みが必要な利用者かを先に確認し、全ルートの制約を一括で外さないでください。

両方とも拒否されたら、認証ヘッダーの有無、発行者、対象 API、有効期限を確認します。識別にはリクエスト ID を使い、トークンをログや外部の解析サイトへ送らないようにします。

一つのルートに複数の認可スコープを並べた場合、少なくとも一つの一致で条件を満たします。両方が必要なら別の認可判定が必要です。統合先で拒否された場合も切り分けます。

参考資料 · [docs.aws.amazon.com](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)

関連記事 · [API Gateway の実行ログが CloudWatch に出ないとき](/p/apigateway-cloudwatch-logging-iam-setup/)
