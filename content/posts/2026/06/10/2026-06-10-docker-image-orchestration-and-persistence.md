---
slug: "docker-image-orchestration-and-persistence"
date: 2026-06-10T10:06:46+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Docker でイメージを更新しても古い画面が残るとき"
description: "タグを更新しても起動中のコンテナの中身は自動では変わりません。イメージとマウントを別々に追います。"
tags: ["Docker", "Storage"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/images/", "/tags/images/page/1/", "/tags/volumes/", "/tags/volumes/page/1/"]
---

タグを更新しても起動中のコンテナの中身は自動では変わりません。イメージとマウントを別々に追います。

## 同じホストで ID を照合する

app:stable は確認対象のローカルタグ、web はコンテナ名の例です。実際の名前を使い、同じ Docker コンテキストで実行します。

```bash
docker image inspect --format '{{.Id}}' app:stable
docker inspect --format '{{.Image}}' web
docker inspect --format '{{range .Mounts}}{{println .Type .Destination}}{{end}}' web
```

## ID が同じでも内容が違う場合

最初の二つが違えば、タグの参照先とコンテナ作成時のイメージが異なります。再作成を計画する前に永続データの場所を確認します。

一致する場合、配信ディレクトリにマウントが重なっていないかを調べます。イメージ内のファイルがマウントの裏に隠れることがあります。

マウントも違わなければ、配信先の複数レプリカとブラウザキャッシュを確認します。切り分けのためにボリュームを消す必要はありません。

参考資料 · [docs.docker.com](https://docs.docker.com/reference/cli/docker/container/inspect/)

関連記事 · [Next.js の CI が遅い。BuildKit が npm ci をやり直す理由を探す](/p/nextjs-buildkit-registry-cache-optimization/)
