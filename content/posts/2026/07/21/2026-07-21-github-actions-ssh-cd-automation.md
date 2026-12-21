---
slug: "github-actions-ssh-cd-automation"
date: 2026-07-21T10:17:22+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "GitHub Actions から SSH で配布した後、変更が見えないとき"
description: "SSH の終了コードが 0 でも、利用者に届く版が変わったかは分かりません。ジョブ、配置先、起動済みアプリの三つを照合します。"
tags: ["Git", "GitHub-Actions", "SSH", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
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

## 3種類の ID をどう比較するか

以下は架空の値です。実際には省略していないコミット ID を用い、ビルド番号とコミットの対応をリリース記録で確認します。

| ジョブ対象 | 配置先 HEAD | 実行中 | 調べる箇所 |
| --- | --- | --- | --- |
| A | B | B | ジョブ開始後にブランチが進んでいないか |
| A | A | B | プロセスの読み込み時刻と起動ディレクトリ |
| A | A | A と B が混在 | 複数の配信先で切り替えが終わったか |

静的な Hugo サイトでは、プロセスの代わりに生成物を比較できます。例として公開中の検索索引と手元の同じ版の索引から記事 URL の集合を取り出します。URL が同じでも本文が更新されたとは限らないため、変更した見出しも1件確認します。

参考資料 · [docs.github.com](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments)

関連記事 · [セルフホストランナーを切り替える前に、どこまで確認できるか](/p/github-actions-self-hosted-runner-migration/)

[Hugo の翻訳漏れを探す。日本語157件と英語155件を照合した記録](/p/hugo-bilingual-permalink-audit/)
