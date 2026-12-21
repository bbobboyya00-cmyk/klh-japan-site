---
slug: "advanced-git-worktree-cherrypick-signing"
date: 2026-12-07T10:59:21+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Git でブランチを切り替えられない。別の worktree はどこにある？"
description: "修正用ブランチを開こうとして別の作業先が表示されたら、先にその場所の変更を確認します。AI ツールと手作業で同じリポジトリを使う場合にも役立ちます。"
tags: ["Git"]
aliases: ["/p/agentic-devops-git-worktree-architecture/", "/tags/worktree/", "/tags/worktree/page/1/"]
lastmod: 2026-12-21T15:00:00+09:00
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

## 同じ HEAD でも未追跡ファイルは共有されない

次を `demo.sh` として保存し、`bash demo.sh` で試します。新しい一時ディレクトリにローカルのリポジトリを2つの作業ツリーで用意します。通信は行いません。

```bash
set -eu
base=$(mktemp -d)
git init -q -b main "$base/demo"
cd "$base/demo"
git -c user.name=Demo -c user.email=demo@example.org commit -qm start --allow-empty
git worktree add -q -b hotfix "$base/side"
echo test > "$base/side/note.txt"
git status --short
git -C "$base/side" status --short
git worktree list --porcelain
```

Git 2.56.1 では最初の status は空で、次の status だけが `?? note.txt` と表示しました。どちらの HEAD も同じコミットを指しますが、ブランチ名と作業場所が違います。`git diff --stat` だけではこの未追跡ファイルは見えません。対象の作業ツリーで status も確認する理由です。

片付ける際は一時ディレクトリの場所を確認し、実験用の demo と side だけを対象にしてください。既存リポジトリで作業ツリーを強制解除する必要はありません。

参考資料 · [git-scm.com](https://git-scm.com/docs/git-worktree)

関連記事 · [マージ後に GitHub Actions のテストが消えたら](/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
