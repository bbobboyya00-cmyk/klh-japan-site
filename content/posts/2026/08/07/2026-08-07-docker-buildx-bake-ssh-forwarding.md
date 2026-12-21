---
slug: "docker-buildx-bake-ssh-forwarding"
date: 2026-08-07T10:05:56+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Buildx Bake で SSH エージェントが見えないとき"
description: "手元で Git が使えても、ビルドに同じ認証手段が渡るとは限りません。エージェント、Bake の対象、RUN のマウントを順に確認し、秘密鍵はイメージにコピーしません。"
tags: ["Docker", "BuildKit", "SSH"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/ssh-key-permission-denied/", "/tags/ssh-key-permission-denied/page/1/"]
---

ローカルの Git が成功しても、Bake のターゲットに SSH ソケットが渡るとは限りません。プライベートリポジトリを取得する前に、接続先を必要としない小さなビルドで境界を確認できます。

## ターゲットとマウントの ID を合わせる

信頼できるローカルビルダーと検証用のエージェントを使います。空のディレクトリに次の順で `docker-bake.hcl` と `Dockerfile` を作ります。ベースイメージとフロントエンドを取得できることが前提です。

```hcl
target "probe" {
  context = "."
  dockerfile = "Dockerfile"
  ssh = [{ id = "default" }]
}
```

```dockerfile
# syntax=docker/dockerfile:1
FROM alpine:3.21
RUN --mount=type=ssh,id=default,required=true test -S "$SSH_AUTH_SOCK"
RUN test -z "${SSH_AUTH_SOCK:-}"
```

## どこまで渡ったか

同じシェルで以下を実行します。`--print` は設定の確認だけです。実際のビルドの設定には機密値が含まれる場合があるため、公開ログには貼り付けません。

```bash
test -S "${SSH_AUTH_SOCK:-}" && echo socket
ssh-add -l >/dev/null && echo identities
docker buildx bake --print probe
```

1. `socket` が出なければ環境変数とソケットを確認します。`identities` が出なければエージェントに検証用の鍵があるかを確認します。
2. 解決された `probe` に `ssh` と `default` があることを確認し、`docker buildx bake --no-cache probe` を実行します。キャッシュされた成功を判定に使わないためです。
3. 最初の `RUN` はソケットの存在を、次は環境変数が引き継がれないことを見ます。比較用に `ssh` の行だけを外し、同じコマンドで最初の `RUN` が失敗するか調べます。

成功してもリモートの読み取り権限やサーバーの本人確認は未検証です。実際の取得では信頼できる経路で確認したホスト鍵を使います。転送されたエージェントは署名を依頼できるので、未確認の Dockerfile に接続しないでください。

## 参考資料と次の手順

- [Docker · Bake target.ssh](https://docs.docker.com/build/bake/reference/#targetssh)
- [Dockerfile · SSH mounts](https://docs.docker.com/reference/dockerfile/#run---mounttypessh)
- [BuildKit の secret がどの RUN まで見えるか、ダミー値で確かめる](/p/docker-buildx-bake-secrets-management/)
- [Next.js の CI が遅い。BuildKit が npm ci をやり直す理由を探す](/p/nextjs-buildkit-registry-cache-optimization/)
