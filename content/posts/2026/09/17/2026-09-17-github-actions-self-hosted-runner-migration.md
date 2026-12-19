---
slug: "github-actions-self-hosted-runner-migration"
date: 2026-09-17T10:13:18+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "セルフホストランナーを切り替える前に、どこまで確認できるか"
description: "古いランナーを停止する前に、新しいマシンだけを選ぶ手動ジョブを準備します。ビルドの失敗と割り当ての失敗を分けるためです。"
tags: ["GitHub-Actions", "runner"]
aliases: ["/p/aws-lightsail-github-actions-selfhosted-runner-cd/", "/p/aws-lightsail-github-actions-selfhosted-runner-cd/"]
lastmod: 2026-12-19T18:15:00+09:00
---

古いランナーを停止する前に、新しいマシンだけを選ぶ手動ジョブを準備します。ビルドの失敗と割り当ての失敗を分けるためです。

## 検証専用ラベルで絞る

信頼できる非公開の検証リポジトリを想定します。pilot を新しい Linux ランナーだけに割り当てます。コード取得や本番の秘密情報は不要です。

```yaml
name: Runner identity
on: workflow_dispatch
permissions: {}
jobs:
  probe:
    runs-on: [self-hosted, linux, pilot]
    steps:
      - run: |
          uname -s
          uname -m
          git --version
```

## 待機中と実行失敗を分ける

待機したままなら、全ラベルが同じランナーに付いているか、グループがリポジトリを許可しているか、端末がオンラインかを確認します。

git が見つからない場合は、サービス実行ユーザーの PATH と対話シェルを比較します。環境変数の一覧を丸ごとログに出す必要はありません。

成功しても成果物の一致までは未確認です。同じコミットを両方でビルドし、テスト結果を比べてから対象ジョブを段階的に移します。

参考資料 · [docs.github.com](https://docs.github.com/en/actions/concepts/runners/self-hosted-runners)

関連記事 · [GitHub Actions だけが Kubernetes に接続できないとき](/p/github-actions-k8s-self-hosted-runner/)
