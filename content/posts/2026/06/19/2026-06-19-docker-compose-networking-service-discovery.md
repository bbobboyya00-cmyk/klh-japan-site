---
slug: "docker-compose-networking-service-discovery"
date: 2026-06-19T10:16:43+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Docker Compose で api には届くのに localhost には届かない理由"
description: "同じホストのコンテナでも、localhost は通常そのコンテナ自身を指します。外部向けのポートを開かずにサービス名で通信する例です。"
tags: ["Docker", "Docker-Compose", "Networking"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/dns/", "/tags/dns/page/1/"]
---

同じホストのコンテナでも、localhost は通常そのコンテナ自身を指します。外部向けのポートを開かずにサービス名で通信する例です。

## 検証用のネットワークを作る

空の検証用フォルダーに compose.yaml として保存します。Docker Compose v2 とイメージを取得できる環境を想定します。

```yaml
services:
  app:
    image: alpine:3.20
    command: ["sleep", "300"]
    networks: [back]
  api:
    image: nginx:alpine
    networks: [back]
networks:
  back: {}
```

## 5 分以内に二つの宛先を比べる

`docker compose up -d` の後、api の起動を待ち、`docker compose exec app wget -qO- http://api/` を試します。NGINX のページが返る想定です。

次に URL を http://localhost/ に変えます。app 側では sleep しか起動していないので、同じページは返りません。名前解決に失敗する場合は所属ネットワークを比較します。

5 分後に app は終了します。検証を終えたら、同じ検証フォルダーで `docker compose down` を実行して今回のコンテナとネットワークを片付けます。

参考資料 · [docs.docker.com](https://docs.docker.com/compose/how-tos/networking/)

関連記事 · [Docker の NGINX からバックエンドだけが見えないとき](/p/nginx-reverse-proxy-docker-multi-tier/)
