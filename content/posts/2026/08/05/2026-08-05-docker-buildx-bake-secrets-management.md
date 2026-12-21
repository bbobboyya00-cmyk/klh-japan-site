---
slug: "docker-buildx-bake-secrets-management"
date: 2026-08-05T10:05:55+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "BuildKit の secret がどの RUN まで見えるか、ダミー値で確かめる"
description: "ビルド時だけ必要な値が次のステップにも残るかを、内容を表示せずに確認します。実際の認証情報は使いません。"
tags: ["Docker", "BuildKit"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/secrets/", "/tags/secrets/page/1/"]
---

ビルド時だけ必要な値が次のステップにも残るかを、内容を表示せずに確認します。実際の認証情報は使いません。

## 存在と不在を別の行で検査する

空の検証用ディレクトリに次の Dockerfile だけを用意します。最初の RUN で空でないこと、次の RUN で見えないことを確認する構成です。

```dockerfile
# syntax=docker/dockerfile:1
FROM alpine:3.20
RUN --mount=type=secret,id=demo,required=true test -s /run/secrets/demo
RUN test ! -e /run/secrets/demo
```

## キャッシュを使わずに比較する

Bash で `DEMO=sample docker buildx build --no-cache --secret id=demo,env=DEMO .` を実行します。イメージの取得には通信が必要です。

次に `docker buildx build --no-cache .` として比較します。必要な secret を渡さないため、最初の RUN で止まるのが期待結果です。Bake を使う場合も対象と ID の対応を確認します。

この検査が示すのはマウントの有効範囲だけです。処理中に別ファイルへコピーした値やログ出力は残り得るので、利用する処理も別途確認します。

参考資料 · [docs.docker.com](https://docs.docker.com/build/building/secrets/)

関連記事 · [Buildx Bake で SSH エージェントが見えないとき](/p/docker-buildx-bake-ssh-forwarding/)
