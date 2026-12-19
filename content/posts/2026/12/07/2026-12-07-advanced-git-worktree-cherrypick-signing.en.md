---
slug: "advanced-git-worktree-cherrypick-signing"
date: 2026-12-07T10:59:22+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Git says the branch is already checked out. Which worktree owns it?"
description: "When a checkout names another directory, check its local changes before moving work. This also applies when a coding assistant shares the repository."
tags: ["Git", "worktree"]
aliases: ["/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/", "/p/agentic-devops-git-worktree-architecture/"]
lastmod: 2026-12-19T18:15:00+09:00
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

Further reading · [git-scm.com](https://git-scm.com/docs/git-worktree)

Related guide · [A GitHub Actions test disappeared after a merge](/en/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
