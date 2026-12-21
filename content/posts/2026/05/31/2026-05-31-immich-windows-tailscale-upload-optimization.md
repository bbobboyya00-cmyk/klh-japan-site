---
slug: "immich-windows-tailscale-upload-optimization"
date: 2026-05-21T17:44:15+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Windows の Immich でアップロード先を見失ったとき"
description: "スマートフォンで送信が終わったのに Windows の想定フォルダーが空なら、まずサーバー側で写真を開けるか確認します。"
tags: ["Docker", "Docker-Compose", "Storage"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/immich/", "/tags/immich/page/1/", "/tags/wsl2/", "/tags/wsl2/page/1/"]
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

## 写真の保存先と DB の保存先を分ける

前の表示だけではホスト側の場所は分かりません。ローカル端末で次を確認します。パスにユーザー名が含まれる場合があるため、出力は公開しません。

```bash
docker inspect --format '{{range .Mounts}}{{println .Destination .Source .Name}}{{end}}' immich_server
```

`Destination` はコンテナ内、`Source` は Docker デーモン側から見た位置です。Docker Desktop で後者が Linux のパスでも、文字列をそのまま Windows のドライブ名に置き換えないでください。名前付きボリュームでは `Name` を Compose の定義と照合します。

データベース用コンテナの保存場所と写真の保存場所は別です。移行前にはオリジナルを1件ダウンロードできるか確認し、写真とデータベースの両方について復元手順を用意します。確認中にファイルを直接移動すると、アプリ内の記録と一致しなくなるおそれがあります。

参考資料 · [docs.docker.com](https://docs.docker.com/reference/cli/docker/container/inspect/)

関連記事 · [Docker でイメージを更新しても古い画面が残るとき](/p/docker-image-orchestration-and-persistence/)
