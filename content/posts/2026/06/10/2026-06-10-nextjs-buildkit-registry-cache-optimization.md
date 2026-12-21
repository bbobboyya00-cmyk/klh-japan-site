---
title: "Next.js の CI が遅い。BuildKit が npm ci をやり直す理由を探す"
slug: "nextjs-buildkit-registry-cache-optimization"
date: 2026-06-10T14:07:51+09:00
draft: false
image: ""
description: "画面の文言だけを変えたビルドで、依存関係のインストールが再実行される箇所を特定します。"
categories: ["DevOps Logistics"]
tags: ["Docker", "BuildKit"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/next.js/", "/tags/next.js/page/1/"]
---

ボタンのラベルを変えただけなのに、毎回 npm ci から始まる。レジストリを増やす前に、ビルドログで最初にキャッシュを使えなかったステップを探します。

## ファイルを渡す順番で何が変わるか

次は単一の npm プロジェクトで、同じベースイメージと作業ディレクトリを使う場合の比較です。A と B は Dockerfile の抜粋を示す記号です。

```text
A  COPY . .
   RUN npm ci
   RUN npm run build

B  COPY package.json package-lock.json ./
   RUN npm ci
   COPY . .
   RUN npm run build
```

A では画面の変更も先頭の COPY の入力です。B ではソースを後から渡すため、依存ファイルが変わらなければインストール層を再利用できる余地があります。ただし、ワークスペースの定義やインストール時のスクリプトが別ファイルを読む場合、B のままでは必要な入力が足りません。

## 3 回のビルドで切り分ける

| 条件 | ログで確認する点 |
|---|---|
| 同じコミットを再実行 | 依存関係の層に CACHED が付くか |
| 画面の文字だけ変更 | npm ci を再利用し、画面のビルドだけが進むか |
| 依存関係とロックファイルを更新 | npm ci がやり直されるか |

ログは Buildx の --progress=plain で比較します。ローカルの node_modules と .next は、意図的に使う場合を除き .dockerignore に含めておきます。

## 新しいランナーでだけ遅い場合

前回の cache-to と今回の cache-from が同じキャッシュ参照を使っているか、読み込みに失敗していないかを見ます。イメージの出力先とキャッシュの保存先は分けます。中間ステージも必要なら mode=max を比較対象に加えます。最後に読み込み、ビルド、書き出しを別々に計り、短縮した処理時間が転送時間で相殺されていないかを確認します。

## 参考資料

- [Docker · Optimize cache usage](https://docs.docker.com/build/cache/optimize/)
- [Docker · Registry cache](https://docs.docker.com/build/cache/backends/registry/)
