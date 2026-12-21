---
slug: "docker-compose-postgres-healthcheck-readiness"
date: 2026-12-01T10:24:24+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "PostgreSQL が running でもアプリの初回接続が失敗する理由"
description: "Compose で起動直後だけ接続に失敗する場合は、コンテナの開始、DB の接続受付、アプリの初期化を別の時刻として記録します。"
tags: ["Docker", "Docker-Compose", "PostgreSQL"]
lastmod: 2026-12-19T18:15:00+09:00
---

Compose で起動直後だけ接続に失敗する場合は、コンテナの開始、DB の接続受付、アプリの初期化を別の時刻として記録します。

## DB コンテナの内側から確認する

サービス名が db で pg_isready を含むイメージを想定します。ログは手元だけで確認し、認証情報を外部に貼り付けないでください。

```bash
docker compose ps
docker compose exec -T db pg_isready
docker compose logs --tail=20 db
```

## 待機を追加する前の判断

アプリの失敗時刻が DB の受付開始より早ければ、DB に healthcheck を定義し、アプリ側の depends_on で condition: service_healthy を使う方法があります。

受付開始後も失敗する場合、DB 内の検査ではアプリからの名前解決や認証まで確認できません。アプリの接続先が localhost になっていないか、同じネットワークに参加しているかを調べます。

接続後にテーブルがないと言われたら、マイグレーションの完了を確認します。稼働中の再接続も別の課題です。固定の待ち時間を延ばしても、この二つは解決できません。

参考資料 · [docs.docker.com](https://docs.docker.com/compose/how-tos/startup-order/)

関連記事 · [Docker Compose で api には届くのに localhost には届かない理由](/p/docker-compose-networking-service-discovery/)
