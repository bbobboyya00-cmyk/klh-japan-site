---
slug: "immich-windows-tailscale-upload-optimization"
date: 2026-05-21T17:44:15+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Windows の Immich でアップロード先を見失ったとき"
description: "スマートフォンで送信が終わったのに Windows の想定フォルダーが空なら、まずサーバー側で写真を開けるか確認します。"
tags: ["Immich", "Docker", "WSL2"]
lastmod: 2026-12-19T18:15:00+09:00
---

スマートフォンで送信が終わったのに Windows の想定フォルダーが空なら、まずサーバー側で写真を開けるか確認します。

## コンテナ側のマウントを確認する

Docker Desktop と WSL2 を使う例です。Compose のディレクトリで実行し、immich_server は一覧に表示されたコンテナ名に置き換えます。

```bash
docker compose ps
docker inspect --format '{{range .Mounts}}{{println .Destination .Type}}{{end}}' immich_server
```

## bind と volume で探す場所が変わる

bind なら Compose 定義のホスト側パスと実際に起動したプロジェクトを比較します。Windows 側と WSL 側から別々の設定を使っていないかも確認します。

volume なら Docker 管理の領域です。エクスプローラーで目的のフォルダーが空でも、直ちに消失とは言えません。確認のためにボリュームを削除しないでください。

サーバーにも写真がない場合は、小さなテスト画像で同一 LAN とリモート接続を比較します。送信時刻と失敗した経路だけを記録し、個人写真や位置情報をログに添付しません。

参考資料 · [docs.docker.com](https://docs.docker.com/reference/cli/docker/container/inspect/)

関連記事 · [Docker でイメージを更新しても古い画面が残るとき](/p/docker-image-orchestration-and-persistence/)
