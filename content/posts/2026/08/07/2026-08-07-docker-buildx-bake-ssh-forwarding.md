---
slug: "docker-buildx-bake-ssh-forwarding"
date: 2026-08-07T10:05:56+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Buildx Bake で SSH エージェントが見えないとき"
description: "手元で Git が使えても、ビルドに同じ認証手段が渡るとは限りません。エージェント、Bake の対象、RUN のマウントを順に確認し、秘密鍵はイメージにコピーしません。"
tags: ["ssh-key-permission-denied"]
lastmod: 2026-12-19T18:15:00+09:00
---

手元で Git が使えても、ビルドに同じ認証手段が渡るとは限りません。エージェント、Bake の対象、RUN のマウントを順に確認し、秘密鍵はイメージにコピーしません。

> 以下のログと数値は読み方を示す例です。環境ごとに出力は異なります。

### SSHフォワーディングの動作原理

Docker Buildx BakeのSSHフォワーディングメカニズムは、ホストマシン上の <code>ssh-agent</code> ソケットをビルド実行中の特定の <code>RUN</code> ステップにのみ一時的にマウントします。これにより、鍵ファイルそのものをファイルシステムにコピーすることなく、ソケット経由で暗号化ハンドシェイクを完結させます。

```text
[ Host SSH Agent ] ---> ( UNIX Domain Socket ) ---> [ Build Container Mount ]
                                                            |
                                                  [ Git Authentication ]
                                                            |
                                                [ Socket Closed on Exit ]
```

ビルドステップ終了と同時にソケットマウントは解除されるため、最終的に生成されるイメージレイヤーにはSSH鍵のデータが一切残存しません。

### 設定ファイルの基本構成

SSHフォワーディングを有効化するには、<code>docker-bake.hcl</code> と <code>Dockerfile</code> の双方が正しく連携するよう設定します。

#### 1. docker-bake.hcl

ターゲットビルドに対して <code>ssh</code> パラメータを定義し、デフォルトのソケットバインドを指定します。

```hcl
target "app" {
  context = "."
  ssh     = ["default"]
}
```

#### 2. Dockerfile

SSH接続を必要とする <code>RUN</code> 命令に対し、<code>--mount=type=ssh</code> オプションを明示的に付与します。

```dockerfile
FROM alpine:3.19

RUN apk add --no-cache git openssh-client

# SSHソケットをマウントしてプライベートリポジトリを取得
RUN --mount=type=ssh \
    git clone git@github.com:company/private-repository.git /app
```

### ローカル環境での実行手順

ホスト環境でビルドを実行する際、<code>ssh-agent</code> が起動しており、対象の鍵が追加されている必要があります。

```bash
# 1. SSH Agentの起動
eval $(ssh-agent -s)

# 2. 秘密鍵の追加
ssh-add ~/.ssh/id_rsa

# 3. 登録済み鍵の確認
ssh-add -l

# 4. Bakeコマンドの実行
docker buildx bake app
```

### パッケージマネージャー依存関係での応用

<code>git clone</code> だけでなく、SSH経由で取得する非公開依存パッケージのインストール処理にも応用可能です。

```dockerfile
FROM node:20-slim

RUN apt-get update && apt-get install -y --no-install-recommends git openssh-client \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /usr/src/app

# npm経由でプライベートリポジトリのパッケージをインストール
RUN --mount=type=ssh \
    npm install git+ssh://git@github.com:company/private-pkg.git
```

### CI/CDパイプラインとの統合

自動化されたCI/CD環境では、リポジトリ内に鍵を直接配置せず、パイプラインのシークレット変数から動的に <code>ssh-agent</code> へ注入します。

#### GitHub Actions 統合例

```yaml
name: Build Container Image

on:
  push:
    branches: [ "main" ]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Code
        uses: actions/checkout@v4

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3

      - name: Setup SSH Keys
        uses: webfactory/ssh-agent@v0.9.0
        with:
          ssh-private-key: ${{ secrets.SSH_PRIVATE_KEY }}

      - name: Build with Buildx Bake
        run: |
          docker buildx bake app
```

#### GitLab CI 統合例

専用の一時ランナーに Buildx と SSH があり、保護されたファイル型変数 DEPLOY_KEY_FILE と検証済みのホスト鍵を用意した場合の抜粋です。

```yaml
build_job:
  stage: build
  before_script:
    - eval "$(ssh-agent -s)"
    - ssh-add "$DEPLOY_KEY_FILE"
  script:
    - docker buildx bake app
```

## 問題の切り分け

実務において発生する主なエラーと原因、対処ワークフローを整理します。

| エラー症状 | 主な原因 | 確認コマンド / 対処方法 |
| :--- | :--- | :--- |
| `Permission denied (publickey)` | ホストの `ssh-agent` に鍵が未登録、またはGitサービス側の公開鍵設定不備 | `ssh-add -l` で鍵の存在を確認し、`ssh-add ~/.ssh/id_rsa` を実行 |
| `SSH_AUTH_SOCK` 関連エラー | ホスト上でAgentプロセスが起動していない | `echo $SSH_AUTH_SOCK` の出力有無を確認し、`eval $(ssh-agent -s)` を再実行 |
| `git: command not found` または `ssh: command not found` | コンテナイメージ側に `git` や `openssh-client` パッケージが未導入 | Dockerfileのベースイメージ準備段階で `apt` や `apk` によるパッケージ追加を実施 |

### システム検証プロトコルログ

ビルド実行時の動作検証、および最終イメージに鍵データが含まれていないことを証明するターミナルログの出力例です。

```text
$ ssh-add -l
2048 SHA256:abc123xyz890... /home/user/.ssh/id_rsa (RSA)

$ docker buildx bake app
[+] Building 4.2s (8/8) FINISHED
 => [internal] load build definition from Dockerfile                              0.0s
 => => transferring dockerfile: 210B                                              0.0s
 => [internal] load .dockerignore                                                 0.0s
 => => transferring context: 2B                                                   0.0s
 => [internal] load metadata for docker.io/library/alpine:3.19                    1.1s
 => [1/3] FROM docker.io/library/alpine:3.19@sha256:c5b54...                     0.0s
 => [2/3] RUN apk add --no-cache git openssh-client                               1.8s
 => [3/3] RUN --mount=type=ssh git clone git@github.com:company/private-repo.git  1.2s
 => exporting to image                                                            0.1s
 => => exporting layers                                                           0.1s
 => => writing image sha256:8f431a...                                             0.0s

$ docker run --rm -it app:latest ls -la /root/.ssh
ls: /root/.ssh: No such file or directory
```

## 運用時の注意点

<b>1. 最小権限原則の適用</b>: CI/CD環境へ注入するSSH鍵には、個人の秘密鍵ではなく、特定リポジトリへの読み取り権限のみを付与したデプロイキー（Deploy Keys）を設定してください。

<b>2. プロトコルの統一</b>: Dockerfile内のリポジトリ指定には、HTTP(S)形式（<code>https://...</code>）ではなく、必ずSSH形式（<code>git@...</code>）を使用してください。

専用の一時エージェントを使い、検証後はそのエージェントだけを終了します。

## 関連資料

- [docs.docker.com](https://docs.docker.com/build/building/secrets/)
- [BuildKit の secret がどの RUN まで見えるか、ダミー値で確かめる](/p/docker-buildx-bake-secrets-management/)
