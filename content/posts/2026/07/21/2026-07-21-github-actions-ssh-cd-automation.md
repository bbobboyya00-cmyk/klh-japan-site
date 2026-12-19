---
slug: "github-actions-ssh-cd-automation"
date: 2026-07-21T10:17:22+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "GitHub Actions から SSH で配布した後、変更が見えないとき"
description: "SSH の終了コードが 0 でも、利用者に届く版が変わったかは分かりません。ジョブ、配置先、起動済みアプリの三つを照合します。"
tags: ["GitHub-Actions", "SSH"]
lastmod: 2026-12-19T18:15:00+09:00
---

SSH の終了コードが 0 でも、利用者に届く版が変わったかは分かりません。ジョブ、配置先、起動済みアプリの三つを照合します。

## 配置先のコミットを確認する

Git で配置する構成を想定します。権限のある検証先のアプリディレクトリで、ファイルを変更せずに確認します。

```bash
git rev-parse HEAD
git status --short
git log -1 --format='%h %s'
```

## どこで版が変わったか

ビルドが対象とした完全な SHA と HEAD を比較します。配布時にブランチ先端を取り直すと、別のコミットを取得する場合があります。

一致しても作業ツリーに変更があれば内容は異なります。不明な変更を強制的に消さず、差分の所有者を確認します。

作業ツリーも一致するなら、実行中の版を示すビルド ID と配信先を照合します。再配布前には承認条件と既知の正常な成果物を確認し、秘密鍵をログに出さないようにします。

参考資料 · [docs.github.com](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments)

関連記事 · [セルフホストランナーを切り替える前に、どこまで確認できるか](/p/github-actions-self-hosted-runner-migration/)
