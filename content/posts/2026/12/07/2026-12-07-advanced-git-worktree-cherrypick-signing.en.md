---
slug: "advanced-git-worktree-cherrypick-signing"
date: 2026-12-07T10:59:22+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Git says the branch is already checked out. Which worktree owns it?"
description: "When a checkout names another directory, check its local changes before moving work. This also applies when a coding assistant shares the repository."
tags: ["Git"]
aliases: ["/p/agentic-devops-git-worktree-architecture/", "/tags/worktree/", "/tags/worktree/page/1/"]
lastmod: 2026-12-21T15:00:00+09:00
---

When a checkout names another directory, check its local changes before moving work. This also applies when a coding assistant shares the repository.

## Match each path to a branch

Run these inside the repository. Only the first command describes all worktrees. The other two describe your current directory.

```bash
git worktree list --porcelain
git status --short
git branch --show-current
```

## If the other path is /work/hotfix

Find branch refs/heads/hotfix and read the worktree line in that same paragraph. Do not pair it with a HEAD from the next entry.

Run git -C /work/hotfix status --short. If it lists files, coordinate with the owner before continuing there or starting a separate branch.

A missing path might be an unplugged volume. Check mounts before removing any registration. Run git diff --stat in the tree you actually edited before committing.

## Same commit, different untracked files

Save this as `demo.sh` and run `bash demo.sh`. It creates a local repository and two worktrees in a fresh temporary directory. It makes no network calls.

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

With Git 2.56.1 the first status printed nothing. The second showed `?? note.txt`. Both HEAD lines referred to the same commit but their branches and paths differed. The untracked file would also escape a check using only `git diff --stat`. That is why the status check belongs in the tree you plan to use.

For cleanup, confirm the temporary location first and remove only the demo and side trees from this experiment. There is no need to force a checkout in a shared repository.

Further reading · [git-scm.com](https://git-scm.com/docs/git-worktree)

Related guide · [A GitHub Actions test disappeared after a merge](/en/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
