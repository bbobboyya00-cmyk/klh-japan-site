---
slug: "advanced-git-worktree-cherrypick-signing"
date: 2026-12-07T10:59:21+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Git でブランチを切り替えられない。別の worktree はどこにある？"
description: "修正用ブランチを開こうとして別の作業先が表示されたら、先にその場所の変更を確認します。AI ツールと手作業で同じリポジトリを使う場合にも役立ちます。"
tags: ["Git", "worktree"]
aliases: ["/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/"]
lastmod: 2026-12-19T18:15:00+09:00
---

修正用ブランチを開こうとして別の作業先が表示されたら、先にその場所の変更を確認します。AI ツールと手作業で同じリポジトリを使う場合にも役立ちます。

## パスとブランチを組にする

リポジトリ内で次の 3 行を実行します。最初のコマンドは全作業先、残りは今いる場所だけが対象です。

```bash
git worktree list --porcelain
git status --short
git branch --show-current
```

## 修正先が /work/hotfix だった場合

一覧で branch refs/heads/hotfix を探し、同じ段落の worktree 行を読みます。別の段落にある HEAD の値とは組み合わせません。

そのパスで git -C /work/hotfix status --short を実行します。出力があれば作業者と確認し、その場所で続きを編集するか、独立した別ブランチを用意します。

外付けドライブが外れている場合もあります。パスが見えなくても登録をすぐに削除せず、まずマウント状態を確認してください。コミット前には編集した側で git diff --stat を確認します。

参考資料 · [git-scm.com](https://git-scm.com/docs/git-worktree)

関連記事 · [マージ後に GitHub Actions のテストが消えたら](/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
