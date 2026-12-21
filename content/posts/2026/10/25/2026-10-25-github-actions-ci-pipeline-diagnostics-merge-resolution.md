---
slug: "github-actions-ci-pipeline-diagnostics-merge-resolution"
date: 2026-10-25T10:35:55+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "マージ後に GitHub Actions のテストが消えたら"
description: "チェックが失敗した場合と実行履歴そのものがない場合では、見る場所が違います。後者ではマージ先のファイル位置とイベント条件から確認します。"
tags: ["Git", "GitHub-Actions", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/gradle/", "/tags/gradle/page/1/", "/tags/ci-cd/", "/tags/ci-cd/page/1/"]
---

PR のテストは成功したのに、マージ後の `main` に実行が一つもない。先に手元の `gradlew test` をやり直しても、GitHub がそのコミットでワークフローを見つけられたかは分かりません。

## 作業中のファイルとコミットを分ける

手元にマージ後のコミットがあり、`HEAD` がそのコミットを指す場合の読み取り専用の確認です。最初の SHA が GitHub の対象と違えばそこで止めます。最後のコマンドには親の履歴が必要です。

```bash
git rev-parse --verify HEAD
git ls-tree -r --name-only HEAD -- .github/workflows/
git log -5 --oneline -- .github/workflows/
git diff --name-status -M HEAD^1 HEAD -- .github/workflows/ docs/
```

たとえば `R100 .github/workflows/ci.yml docs/ci.yml` と表示されれば、内容は同じでも場所が変わっています。GitHub が読み込むのは `.github/workflows/` 直下の YAML です。ワークツリーに未コミットの修正版がある場合も、`git ls-tree` には出ません。

## ファイルがあるならイベントを比較する

`git show HEAD:.github/workflows/ci.yml` で対象の版を開き、以下の組み合わせを確認します。ファイル名は一覧に合わせてください。

| 設定 | main 向け PR の更新 | main へマージした後の push |
| --- | --- | --- |
| `pull_request` だけ | 対象 | 対象外 |
| `push` の `branches: [main]` だけ | PR イベントは対象外 | 対象 |
| 両方 | 対象 | 対象 |

他のフィルターがない場合のイベント判定です。パス条件、権限、Actions の有効化、コミットメッセージも確認します。

## 修正後の観測点

レビュー用ブランチで定義を元の場所に戻し、必要なイベントだけを登録します。マージ後は実行のイベントが `push` で、対象 SHA とテスト件数が意図どおりか確認します。PR の必須チェックが Pending なら、別の問題として下の手順を使います。

## 参考資料と次の手順

- [GitHub · Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [Git · ls-tree](https://git-scm.com/docs/git-ls-tree)
- [GitHub Actions の必須チェックが Pending のままになる条件](/p/github-actions-conditional-job-skip/)
- [GitHub Actions から SSH で配布した後、変更が見えないとき](/p/github-actions-ssh-cd-automation/)
